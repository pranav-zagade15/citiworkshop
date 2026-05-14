from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.db import init_schema
from app.dependencies import current_user, require_roles
from app.models import Employee
from app.schemas import EmployeeCreate, EmployeeListResponse, EmployeeResponse, EmployeeUpdate

router = APIRouter(prefix="/employees", tags=["employees"])


def get_employee_or_404(db: Session, employee_id: int) -> Employee:
    employee = db.get(Employee, employee_id)
    if employee is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Employee not found")
    return employee


def can_view_employee(user: dict, employee: Employee) -> bool:
    if user["role"] in {"manager", "hr_admin"}:
        return True
    return user.get("employee_id") == employee.id


def commit_employee(db: Session, employee: Employee) -> Employee:
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        message = "Employee number or email already exists"
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=message) from exc
    db.refresh(employee)
    return employee


@router.post("", response_model=EmployeeResponse, status_code=status.HTTP_201_CREATED)
def create_employee(
    payload: EmployeeCreate,
    db: Session = Depends(get_db),
    _user: dict = Depends(require_roles("hr_admin")),
):
    init_schema()
    employee = Employee(**payload.model_dump())
    db.add(employee)
    return commit_employee(db, employee)


@router.get("", response_model=EmployeeListResponse)
def list_employees(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
    search: str | None = Query(default=None, max_length=120),
    department_id: int | None = Query(default=None, ge=1),
    status_filter: str | None = Query(default=None, alias="status", max_length=30),
    db: Session = Depends(get_db),
    _user: dict = Depends(require_roles("manager", "hr_admin")),
):
    init_schema()
    query = select(Employee)

    if search:
        term = f"%{search.strip().lower()}%"
        query = query.where(
            or_(
                func.lower(Employee.employee_number).like(term),
                func.lower(Employee.first_name).like(term),
                func.lower(Employee.last_name).like(term),
                func.lower(Employee.email).like(term),
                func.lower(Employee.title).like(term),
            )
        )

    if department_id:
        query = query.where(Employee.department_id == department_id)

    if status_filter:
        query = query.where(Employee.status == status_filter.strip().lower())

    count_query = select(func.count()).select_from(query.subquery())
    total = db.scalar(count_query) or 0
    items = db.scalars(
        query.order_by(Employee.last_name, Employee.first_name)
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    return EmployeeListResponse(items=items, total=total, page=page, page_size=page_size)


@router.get("/{employee_id}", response_model=EmployeeResponse)
def get_employee(
    employee_id: int,
    db: Session = Depends(get_db),
    user: dict = Depends(current_user),
):
    init_schema()
    employee = get_employee_or_404(db, employee_id)
    if not can_view_employee(user, employee):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient role")
    return employee


@router.put("/{employee_id}", response_model=EmployeeResponse)
def update_employee(
    employee_id: int,
    payload: EmployeeUpdate,
    db: Session = Depends(get_db),
    _user: dict = Depends(require_roles("hr_admin")),
):
    init_schema()
    employee = get_employee_or_404(db, employee_id)
    updates = payload.model_dump(exclude_unset=True)

    if updates.get("manager_id") == employee_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Employee cannot manage themselves")

    for field, value in updates.items():
        setattr(employee, field, value)

    return commit_employee(db, employee)


@router.delete("/{employee_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_employee(
    employee_id: int,
    db: Session = Depends(get_db),
    _user: dict = Depends(require_roles("hr_admin")),
):
    init_schema()
    employee = get_employee_or_404(db, employee_id)
    try:
        db.delete(employee)
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Employee is referenced by other records and cannot be deleted",
        ) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)
