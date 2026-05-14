from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.db import init_schema
from app.dependencies import current_user, require_roles
from app.models import DevelopmentPlan, Employee, TrainingCourse, TrainingRecord
from app.schemas import (
    DevelopmentPlanCreate,
    DevelopmentPlanListResponse,
    DevelopmentPlanResponse,
    DevelopmentPlanUpdate,
    TrainingRecordCreate,
    TrainingRecordListResponse,
    TrainingRecordResponse,
    TrainingRecordUpdate,
)

router = APIRouter(tags=["training-development"])


def get_employee_or_404(db: Session, employee_id: int) -> Employee:
    employee = db.get(Employee, employee_id)
    if employee is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Employee does not exist")
    return employee


def get_course_or_404(db: Session, course_id: int) -> TrainingCourse:
    course = db.get(TrainingCourse, course_id)
    if course is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Training course does not exist")
    return course


def can_view_employee_record(user: dict, employee: Employee) -> bool:
    if user["role"] == "hr_admin":
        return True
    if user.get("employee_id") == employee.id:
        return True
    return user["role"] == "manager" and employee.manager_id == user.get("employee_id")


def can_manage_employee_record(user: dict, employee: Employee) -> bool:
    if user["role"] == "hr_admin":
        return True
    return user["role"] == "manager" and employee.manager_id == user.get("employee_id")


def validate_plan_state(status_value: str, progress: int, completed_at: date | None) -> None:
    if status_value == "completed" and (progress != 100 or completed_at is None):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Completed development plans require 100 percent progress and completion date",
        )
    if progress == 100 and status_value != "completed":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="100 percent progress requires completed status")


def validate_training_state(status_value: str, completed_at: date | None) -> None:
    if status_value == "completed" and completed_at is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Completed training requires completion date")
    if completed_at is not None and status_value != "completed":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Completion date requires completed status")


def persist(db: Session, record):
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid related record reference") from exc
    db.refresh(record)
    return record


@router.post("/development-plans", response_model=DevelopmentPlanResponse, status_code=status.HTTP_201_CREATED)
def create_development_plan(
    payload: DevelopmentPlanCreate,
    db: Session = Depends(get_db),
    user: dict = Depends(require_roles("manager", "hr_admin")),
):
    init_schema()
    employee = get_employee_or_404(db, payload.employee_id)
    if not can_manage_employee_record(user, employee):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient role")
    validate_plan_state(payload.status, payload.progress_percent, payload.completed_at)
    plan = DevelopmentPlan(**payload.model_dump(exclude={"start_date"}), start_date=payload.start_date or date.today())
    db.add(plan)
    return persist(db, plan)


@router.get("/development-plans", response_model=DevelopmentPlanListResponse)
def list_development_plans(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
    employee_id: int | None = Query(default=None, ge=1),
    status_filter: str | None = Query(default=None, alias="status", max_length=30),
    search: str | None = Query(default=None, max_length=120),
    db: Session = Depends(get_db),
    user: dict = Depends(current_user),
):
    init_schema()
    query = select(DevelopmentPlan).join(Employee, DevelopmentPlan.employee_id == Employee.id)
    if user["role"] == "employee":
        query = query.where(DevelopmentPlan.employee_id == user.get("employee_id"))
    elif user["role"] == "manager":
        query = query.where((Employee.manager_id == user.get("employee_id")) | (Employee.id == user.get("employee_id")))
    if employee_id:
        query = query.where(DevelopmentPlan.employee_id == employee_id)
    if status_filter:
        query = query.where(DevelopmentPlan.status == status_filter.strip().lower())
    if search:
        term = f"%{search.strip().lower()}%"
        query = query.where(or_(func.lower(DevelopmentPlan.title).like(term), func.lower(DevelopmentPlan.career_goal).like(term)))

    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    items = db.scalars(
        query.order_by(DevelopmentPlan.target_date.asc().nullslast(), DevelopmentPlan.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return DevelopmentPlanListResponse(items=items, total=total, page=page, page_size=page_size)


@router.get("/development-plans/{plan_id}", response_model=DevelopmentPlanResponse)
def get_development_plan(plan_id: int, db: Session = Depends(get_db), user: dict = Depends(current_user)):
    init_schema()
    plan = db.get(DevelopmentPlan, plan_id)
    if plan is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Development plan not found")
    if not can_view_employee_record(user, plan.employee):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient role")
    return plan


@router.put("/development-plans/{plan_id}", response_model=DevelopmentPlanResponse)
def update_development_plan(
    plan_id: int,
    payload: DevelopmentPlanUpdate,
    db: Session = Depends(get_db),
    user: dict = Depends(require_roles("manager", "hr_admin")),
):
    init_schema()
    plan = db.get(DevelopmentPlan, plan_id)
    if plan is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Development plan not found")
    if not can_manage_employee_record(user, plan.employee):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient role")
    updates = payload.model_dump(exclude_unset=True)
    next_status = updates.get("status", plan.status)
    next_progress = updates.get("progress_percent", plan.progress_percent)
    next_completed_at = updates.get("completed_at", plan.completed_at)
    validate_plan_state(next_status, next_progress, next_completed_at)
    for field, value in updates.items():
        setattr(plan, field, value)
    return persist(db, plan)


@router.delete("/development-plans/{plan_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_development_plan(
    plan_id: int,
    db: Session = Depends(get_db),
    user: dict = Depends(require_roles("manager", "hr_admin")),
):
    init_schema()
    plan = db.get(DevelopmentPlan, plan_id)
    if plan is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Development plan not found")
    if not can_manage_employee_record(user, plan.employee):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient role")
    db.delete(plan)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/training-records", response_model=TrainingRecordResponse, status_code=status.HTTP_201_CREATED)
def create_training_record(
    payload: TrainingRecordCreate,
    db: Session = Depends(get_db),
    user: dict = Depends(require_roles("manager", "hr_admin")),
):
    init_schema()
    employee = get_employee_or_404(db, payload.employee_id)
    get_course_or_404(db, payload.course_id)
    if not can_manage_employee_record(user, employee):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient role")
    validate_training_state(payload.status, payload.completed_at)
    record = TrainingRecord(**payload.model_dump())
    db.add(record)
    return persist(db, record)


@router.get("/training-records", response_model=TrainingRecordListResponse)
def list_training_records(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
    employee_id: int | None = Query(default=None, ge=1),
    status_filter: str | None = Query(default=None, alias="status", max_length=30),
    course_id: int | None = Query(default=None, ge=1),
    db: Session = Depends(get_db),
    user: dict = Depends(current_user),
):
    init_schema()
    query = select(TrainingRecord).join(Employee, TrainingRecord.employee_id == Employee.id)
    if user["role"] == "employee":
        query = query.where(TrainingRecord.employee_id == user.get("employee_id"))
    elif user["role"] == "manager":
        query = query.where((Employee.manager_id == user.get("employee_id")) | (Employee.id == user.get("employee_id")))
    if employee_id:
        query = query.where(TrainingRecord.employee_id == employee_id)
    if status_filter:
        query = query.where(TrainingRecord.status == status_filter.strip().lower())
    if course_id:
        query = query.where(TrainingRecord.course_id == course_id)
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    items = db.scalars(
        query.order_by(TrainingRecord.due_date.asc().nullslast(), TrainingRecord.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return TrainingRecordListResponse(items=items, total=total, page=page, page_size=page_size)


@router.get("/training-records/{record_id}", response_model=TrainingRecordResponse)
def get_training_record(record_id: int, db: Session = Depends(get_db), user: dict = Depends(current_user)):
    init_schema()
    record = db.get(TrainingRecord, record_id)
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Training record not found")
    if not can_view_employee_record(user, record.employee):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient role")
    return record


@router.put("/training-records/{record_id}", response_model=TrainingRecordResponse)
def update_training_record(
    record_id: int,
    payload: TrainingRecordUpdate,
    db: Session = Depends(get_db),
    user: dict = Depends(require_roles("manager", "hr_admin")),
):
    init_schema()
    record = db.get(TrainingRecord, record_id)
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Training record not found")
    if not can_manage_employee_record(user, record.employee):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient role")
    updates = payload.model_dump(exclude_unset=True)
    if "course_id" in updates:
        get_course_or_404(db, updates["course_id"])
    next_status = updates.get("status", record.status)
    next_completed_at = updates.get("completed_at", record.completed_at)
    validate_training_state(next_status, next_completed_at)
    for field, value in updates.items():
        setattr(record, field, value)
    return persist(db, record)


@router.delete("/training-records/{record_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_training_record(
    record_id: int,
    db: Session = Depends(get_db),
    user: dict = Depends(require_roles("manager", "hr_admin")),
):
    init_schema()
    record = db.get(TrainingRecord, record_id)
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Training record not found")
    if not can_manage_employee_record(user, record.employee):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient role")
    db.delete(record)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
