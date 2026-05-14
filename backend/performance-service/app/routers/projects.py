from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.db import init_schema
from app.dependencies import require_roles
from app.models import Department, Employee, EmployeeProject, Project

router = APIRouter(prefix="/projects", tags=["projects"])


@router.get("")
def list_projects(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
    search: str | None = Query(default=None, max_length=120),
    status: str | None = Query(default=None, max_length=30),
    db: Session = Depends(get_db),
    _user: dict = Depends(require_roles("manager", "hr_admin")),
):
    init_schema()
    team_size = (
        select(EmployeeProject.project_id, func.count(EmployeeProject.id).label("team_size"))
        .group_by(EmployeeProject.project_id)
        .subquery()
    )
    query = (
        select(
            Project.id,
            Project.name,
            Project.department_id,
            Project.manager_id,
            Project.status,
            Project.delivery_status,
            Project.start_date,
            Project.end_date,
            Project.project_performance_score,
            Project.completion_percentage,
            Project.team_performance_score,
            Department.name.label("department_name"),
            Employee.first_name,
            Employee.last_name,
            func.coalesce(team_size.c.team_size, 0).label("team_size"),
        )
        .outerjoin(Department, Department.id == Project.department_id)
        .outerjoin(Employee, Employee.id == Project.manager_id)
        .outerjoin(team_size, team_size.c.project_id == Project.id)
    )

    if search:
        term = f"%{search.strip().lower()}%"
        query = query.where(
            or_(
                func.lower(Project.name).like(term),
                func.lower(Department.name).like(term),
                func.lower(Project.delivery_status).like(term),
            )
        )
    if status:
        query = query.where(Project.status == status.strip().lower())

    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows = db.execute(
        query.order_by(Project.end_date.desc().nullslast(), Project.name)
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    return {
        "items": [
            {
                "id": row.id,
                "name": row.name,
                "department_id": row.department_id,
                "manager_id": row.manager_id,
                "status": row.status,
                "delivery_status": row.delivery_status,
                "start_date": row.start_date,
                "end_date": row.end_date,
                "project_performance_score": float(row.project_performance_score),
                "completion_percentage": row.completion_percentage,
                "team_performance_score": float(row.team_performance_score),
                "department_name": row.department_name,
                "manager_name": f"{row.first_name} {row.last_name}" if row.first_name else None,
                "team_size": row.team_size,
            }
            for row in rows
        ],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.get("/assignments")
def list_project_assignments(
    project_id: int | None = Query(default=None, ge=1),
    db: Session = Depends(get_db),
    _user: dict = Depends(require_roles("manager", "hr_admin")),
):
    init_schema()
    query = (
        select(
            EmployeeProject.id,
            EmployeeProject.employee_id,
            EmployeeProject.project_id,
            EmployeeProject.allocation_percent,
            EmployeeProject.role,
            Employee.first_name,
            Employee.last_name,
            Project.name.label("project_name"),
        )
        .join(Employee, Employee.id == EmployeeProject.employee_id)
        .join(Project, Project.id == EmployeeProject.project_id)
    )
    if project_id:
        query = query.where(EmployeeProject.project_id == project_id)
    rows = db.execute(query.order_by(Project.name, Employee.last_name, Employee.first_name)).all()

    return {
        "items": [
            {
                "id": row.id,
                "employee_id": row.employee_id,
                "project_id": row.project_id,
                "allocation_percent": row.allocation_percent,
                "role": row.role,
                "employee_name": f"{row.first_name} {row.last_name}",
                "project_name": row.project_name,
            }
            for row in rows
        ]
    }
