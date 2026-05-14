from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.db import init_schema
from app.dependencies import current_user, require_roles
from app.models import Competency, Employee, EmployeeSkill
from app.schemas import (
    CompetencyCreate,
    CompetencyListResponse,
    CompetencyResponse,
    CompetencyUpdate,
    EmployeeSkillCreate,
    EmployeeSkillListResponse,
    EmployeeSkillResponse,
    EmployeeSkillUpdate,
)

router = APIRouter(tags=["skills"])


def get_competency_or_404(db: Session, competency_id: int) -> Competency:
    competency = db.get(Competency, competency_id)
    if competency is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Competency not found")
    return competency


def get_employee_or_404(db: Session, employee_id: int) -> Employee:
    employee = db.get(Employee, employee_id)
    if employee is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Employee does not exist")
    return employee


def get_skill_or_404(db: Session, skill_id: int) -> EmployeeSkill:
    skill = db.get(EmployeeSkill, skill_id)
    if skill is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Employee skill assignment not found")
    return skill


def can_view_employee_skills(user: dict, employee: Employee) -> bool:
    if user["role"] == "hr_admin":
        return True
    if user.get("employee_id") == employee.id:
        return True
    return user["role"] == "manager" and employee.manager_id == user.get("employee_id")


def can_manage_employee_skills(user: dict, employee: Employee) -> bool:
    if user["role"] == "hr_admin":
        return True
    return user["role"] == "manager" and employee.manager_id == user.get("employee_id")


def persist(db: Session, record):
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Record already exists or is referenced") from exc
    db.refresh(record)
    return record


@router.post("/competencies", response_model=CompetencyResponse, status_code=status.HTTP_201_CREATED)
def create_competency(
    payload: CompetencyCreate,
    db: Session = Depends(get_db),
    _user: dict = Depends(require_roles("hr_admin")),
):
    init_schema()
    competency = Competency(**payload.model_dump())
    db.add(competency)
    return persist(db, competency)


@router.get("/competencies", response_model=CompetencyListResponse)
def list_competencies(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
    search: str | None = Query(default=None, max_length=120),
    category: str | None = Query(default=None, max_length=80),
    db: Session = Depends(get_db),
    _user: dict = Depends(current_user),
):
    init_schema()
    query = select(Competency)

    if search:
        term = f"%{search.strip().lower()}%"
        query = query.where(
            or_(
                func.lower(Competency.name).like(term),
                func.lower(Competency.category).like(term),
                func.lower(Competency.description).like(term),
            )
        )
    if category:
        query = query.where(func.lower(Competency.category) == category.strip().lower())

    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    items = db.scalars(
        query.order_by(Competency.category, Competency.name)
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return CompetencyListResponse(items=items, total=total, page=page, page_size=page_size)


@router.get("/competencies/{competency_id}", response_model=CompetencyResponse)
def get_competency(
    competency_id: int,
    db: Session = Depends(get_db),
    _user: dict = Depends(current_user),
):
    init_schema()
    return get_competency_or_404(db, competency_id)


@router.put("/competencies/{competency_id}", response_model=CompetencyResponse)
def update_competency(
    competency_id: int,
    payload: CompetencyUpdate,
    db: Session = Depends(get_db),
    _user: dict = Depends(require_roles("hr_admin")),
):
    init_schema()
    competency = get_competency_or_404(db, competency_id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(competency, field, value)
    return persist(db, competency)


@router.delete("/competencies/{competency_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_competency(
    competency_id: int,
    db: Session = Depends(get_db),
    _user: dict = Depends(require_roles("hr_admin")),
):
    init_schema()
    competency = get_competency_or_404(db, competency_id)
    try:
        db.delete(competency)
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Competency is assigned to employees and cannot be deleted",
        ) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/employee-skills", response_model=EmployeeSkillResponse, status_code=status.HTTP_201_CREATED)
def assign_employee_skill(
    payload: EmployeeSkillCreate,
    db: Session = Depends(get_db),
    user: dict = Depends(require_roles("manager", "hr_admin")),
):
    init_schema()
    employee = get_employee_or_404(db, payload.employee_id)
    get_competency_or_404(db, payload.competency_id)
    if not can_manage_employee_skills(user, employee):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient role")

    existing = db.scalar(
        select(EmployeeSkill).where(
            EmployeeSkill.employee_id == payload.employee_id,
            EmployeeSkill.competency_id == payload.competency_id,
        )
    )
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Employee already has this competency assigned")

    skill = EmployeeSkill(**payload.model_dump(exclude={"assessed_at"}), assessed_at=payload.assessed_at or date.today())
    db.add(skill)
    return persist(db, skill)


@router.get("/employee-skills", response_model=EmployeeSkillListResponse)
def list_employee_skills(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
    employee_id: int | None = Query(default=None, ge=1),
    competency_id: int | None = Query(default=None, ge=1),
    level: int | None = Query(default=None, ge=1, le=4),
    db: Session = Depends(get_db),
    user: dict = Depends(current_user),
):
    init_schema()
    query = select(EmployeeSkill).join(Employee, EmployeeSkill.employee_id == Employee.id)

    if user["role"] == "employee":
        query = query.where(EmployeeSkill.employee_id == user.get("employee_id"))
    elif user["role"] == "manager":
        query = query.where((Employee.manager_id == user.get("employee_id")) | (Employee.id == user.get("employee_id")))

    if employee_id:
        query = query.where(EmployeeSkill.employee_id == employee_id)
    if competency_id:
        query = query.where(EmployeeSkill.competency_id == competency_id)
    if level:
        query = query.where(EmployeeSkill.current_level == level)

    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    items = db.scalars(
        query.order_by(EmployeeSkill.assessed_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return EmployeeSkillListResponse(items=items, total=total, page=page, page_size=page_size)


@router.get("/employee-skills/{skill_id}", response_model=EmployeeSkillResponse)
def get_employee_skill(
    skill_id: int,
    db: Session = Depends(get_db),
    user: dict = Depends(current_user),
):
    init_schema()
    skill = get_skill_or_404(db, skill_id)
    if not can_view_employee_skills(user, skill.employee):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient role")
    return skill


@router.put("/employee-skills/{skill_id}", response_model=EmployeeSkillResponse)
def update_employee_skill(
    skill_id: int,
    payload: EmployeeSkillUpdate,
    db: Session = Depends(get_db),
    user: dict = Depends(require_roles("manager", "hr_admin")),
):
    init_schema()
    skill = get_skill_or_404(db, skill_id)
    if not can_manage_employee_skills(user, skill.employee):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient role")

    updates = payload.model_dump(exclude_unset=True)
    if "assessed_at" in updates and updates["assessed_at"] is None:
        updates["assessed_at"] = date.today()
    for field, value in updates.items():
        setattr(skill, field, value)
    return persist(db, skill)


@router.delete("/employee-skills/{skill_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_employee_skill(
    skill_id: int,
    db: Session = Depends(get_db),
    user: dict = Depends(require_roles("manager", "hr_admin")),
):
    init_schema()
    skill = get_skill_or_404(db, skill_id)
    if not can_manage_employee_skills(user, skill.employee):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient role")
    db.delete(skill)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
