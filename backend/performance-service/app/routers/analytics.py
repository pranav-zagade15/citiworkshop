from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends, Query
from sqlalchemy import case, cast, desc, Float, func, literal, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.db import init_schema
from app.dependencies import current_user
from app.models import Competency, Department, DevelopmentPlan, Employee, EmployeeProject, EmployeeSkill, PerformanceReview, Project, TrainingRecord

router = APIRouter(prefix="/analytics", tags=["analytics"])
ATTRITION_REFERENCE_DATE = date(2026, 5, 13)


def as_float(value, fallback: float = 0) -> float:
    if value is None:
        return fallback
    if isinstance(value, Decimal):
        return float(value)
    return value


def percent(part: int, total: int) -> float:
    return round((part / total) * 100, 1) if total else 0


def apply_employee_scope(query, user: dict):
    if user["role"] == "employee":
        return query.where(Employee.id == user.get("employee_id"))
    if user["role"] == "manager":
        return query.where((Employee.manager_id == user.get("employee_id")) | (Employee.id == user.get("employee_id")))
    return query


def apply_employee_filters(query, department: int | None, employee: int | None):
    if department:
        query = query.where(Employee.department_id == department)
    if employee:
        query = query.where(Employee.id == employee)
    return query


def review_average_subquery(rating: float | None = None):
    query = select(
        PerformanceReview.employee_id.label("employee_id"),
        func.avg(cast(PerformanceReview.rating, Float)).label("avg_rating"),
        func.count(PerformanceReview.id).label("review_count"),
    )
    if rating:
        query = query.where(PerformanceReview.rating >= rating)
    return query.group_by(PerformanceReview.employee_id).subquery()


def completed_plans_subquery():
    return (
        select(
            DevelopmentPlan.employee_id.label("employee_id"),
            func.count(DevelopmentPlan.id).label("completed_plans"),
        )
        .where(DevelopmentPlan.status == "completed")
        .group_by(DevelopmentPlan.employee_id)
        .subquery()
    )


def completed_training_subquery():
    return (
        select(
            TrainingRecord.employee_id.label("employee_id"),
            func.count(TrainingRecord.id).label("completed_training"),
        )
        .where(TrainingRecord.status == "completed")
        .group_by(TrainingRecord.employee_id)
        .subquery()
    )


def skill_summary_subquery():
    return (
        select(
            EmployeeSkill.employee_id.label("employee_id"),
            func.avg(EmployeeSkill.current_level).label("avg_skill_level"),
            func.count(EmployeeSkill.id).label("skill_count"),
            func.sum(case((EmployeeSkill.current_level < EmployeeSkill.target_level, 1), else_=0)).label("gap_count"),
        )
        .group_by(EmployeeSkill.employee_id)
        .subquery()
    )


def attrition_risk_subquery():
    reviews = (
        select(
            PerformanceReview.employee_id.label("employee_id"),
            func.avg(cast(PerformanceReview.rating, Float)).label("avg_rating"),
            func.sum(case((PerformanceReview.rating <= 2.5, 1), else_=0)).label("low_review_count"),
        )
        .group_by(PerformanceReview.employee_id)
        .subquery()
    )
    training = (
        select(
            TrainingRecord.employee_id.label("employee_id"),
            func.sum(case(((TrainingRecord.due_date < ATTRITION_REFERENCE_DATE) & (TrainingRecord.status != "completed"), 1), else_=0)).label("overdue_training"),
        )
        .group_by(TrainingRecord.employee_id)
        .subquery()
    )
    plans = (
        select(
            DevelopmentPlan.employee_id.label("employee_id"),
            func.sum(case((DevelopmentPlan.status != "completed", 1), else_=0)).label("incomplete_plans"),
            func.sum(case(((DevelopmentPlan.target_date < ATTRITION_REFERENCE_DATE) & (DevelopmentPlan.status.not_in(["completed", "cancelled"])), 1), else_=0)).label("delayed_plans"),
        )
        .group_by(DevelopmentPlan.employee_id)
        .subquery()
    )
    skills = (
        select(
            EmployeeSkill.employee_id.label("employee_id"),
            func.avg(EmployeeSkill.current_level).label("avg_skill_level"),
            func.sum(case((EmployeeSkill.current_level < EmployeeSkill.target_level, 1), else_=0)).label("skill_gaps"),
        )
        .group_by(EmployeeSkill.employee_id)
        .subquery()
    )
    score = (
        case((func.coalesce(reviews.c.avg_rating, 5) < 3, 30), else_=0)
        + case((func.coalesce(reviews.c.low_review_count, 0) >= 2, 20), else_=func.coalesce(reviews.c.low_review_count, 0) * 8)
        + case((func.coalesce(training.c.overdue_training, 0) >= 2, 15), else_=func.coalesce(training.c.overdue_training, 0) * 7)
        + case((func.coalesce(plans.c.delayed_plans, 0) > 0, 15), else_=0)
        + case((func.coalesce(plans.c.incomplete_plans, 0) > 0, 8), else_=0)
        + case((func.coalesce(skills.c.avg_skill_level, 4) < 2.5, 12), else_=0)
        + case((func.coalesce(skills.c.skill_gaps, 0) >= 3, 10), else_=func.coalesce(skills.c.skill_gaps, 0) * 2)
    ).label("risk_score")

    return (
        select(
            Employee.id.label("employee_id"),
            func.coalesce(reviews.c.avg_rating, 0).label("avg_rating"),
            func.coalesce(reviews.c.low_review_count, 0).label("low_review_count"),
            func.coalesce(training.c.overdue_training, 0).label("overdue_training"),
            func.coalesce(plans.c.incomplete_plans, 0).label("incomplete_plans"),
            func.coalesce(plans.c.delayed_plans, 0).label("delayed_plans"),
            func.coalesce(skills.c.avg_skill_level, 0).label("avg_skill_level"),
            func.coalesce(skills.c.skill_gaps, 0).label("skill_gaps"),
            score,
        )
        .select_from(Employee)
        .outerjoin(reviews, reviews.c.employee_id == Employee.id)
        .outerjoin(training, training.c.employee_id == Employee.id)
        .outerjoin(plans, plans.c.employee_id == Employee.id)
        .outerjoin(skills, skills.c.employee_id == Employee.id)
        .subquery()
    )


def attrition_risk_level(score: float) -> str:
    if score >= 45:
        return "High Risk"
    if score >= 25:
        return "Medium Risk"
    return "Low Risk"


def attrition_risk_factors(row) -> list[str]:
    factors = []
    if as_float(row.avg_rating) and as_float(row.avg_rating) < 3:
        factors.append("low performance ratings")
    if row.low_review_count >= 2:
        factors.append("repeated low review scores")
    if row.overdue_training:
        factors.append("overdue training")
    if row.delayed_plans:
        factors.append("delayed development plan")
    elif row.incomplete_plans:
        factors.append("incomplete development plan")
    if as_float(row.avg_skill_level) and as_float(row.avg_skill_level) < 2.5:
        factors.append("low competency levels")
    if row.skill_gaps >= 3:
        factors.append("multiple skill gaps")
    return factors or ["stable engagement signals"]


def scoped_project_ids(user: dict):
    query = select(Project.id)
    if user["role"] == "employee":
        query = query.join(EmployeeProject, EmployeeProject.project_id == Project.id).where(EmployeeProject.employee_id == user.get("employee_id"))
    elif user["role"] == "manager":
        assigned_projects = select(EmployeeProject.project_id).where(EmployeeProject.employee_id == user.get("employee_id"))
        query = query.where((Project.manager_id == user.get("employee_id")) | (Project.id.in_(assigned_projects)))
    return query


@router.get("/summary")
def analytics_summary(
    department: int | None = Query(default=None, ge=1),
    employee: int | None = Query(default=None, ge=1),
    skill_level: int | None = Query(default=None, ge=1, le=4),
    rating: float | None = Query(default=None, ge=1, le=5),
    db: Session = Depends(get_db),
    user: dict = Depends(current_user),
):
    init_schema()
    employee_query = apply_employee_filters(apply_employee_scope(select(Employee.id), user), department, employee).subquery()
    employee_ids = select(employee_query.c.id)

    review_query = select(
        func.count(PerformanceReview.id).label("reviews"),
        func.avg(cast(PerformanceReview.rating, Float)).label("avg_rating"),
    ).where(PerformanceReview.employee_id.in_(employee_ids))
    if rating:
        review_query = review_query.where(PerformanceReview.rating >= rating)
    review_stats = db.execute(review_query).one()

    skill_query = select(
        func.count(EmployeeSkill.id).label("skills"),
        func.sum(case((EmployeeSkill.current_level < EmployeeSkill.target_level, 1), else_=0)).label("skill_gaps"),
        func.avg(EmployeeSkill.current_level).label("avg_skill_level"),
    ).where(EmployeeSkill.employee_id.in_(employee_ids))
    if skill_level:
        skill_query = skill_query.where(EmployeeSkill.current_level == skill_level)
    skill_stats = db.execute(skill_query).one()

    total_training = db.scalar(select(func.count(TrainingRecord.id)).where(TrainingRecord.employee_id.in_(employee_ids))) or 0
    completed_training = (
        db.scalar(
            select(func.count(TrainingRecord.id)).where(
                TrainingRecord.employee_id.in_(employee_ids),
                TrainingRecord.status == "completed",
            )
        )
        or 0
    )
    completed_plans = (
        db.scalar(
            select(func.count(DevelopmentPlan.id)).where(
                DevelopmentPlan.employee_id.in_(employee_ids),
                DevelopmentPlan.status == "completed",
            )
        )
        or 0
    )
    total_plans = db.scalar(select(func.count(DevelopmentPlan.id)).where(DevelopmentPlan.employee_id.in_(employee_ids))) or 0
    high_performers = (
        db.scalar(
            select(func.count()).select_from(
                select(PerformanceReview.employee_id)
                .where(PerformanceReview.employee_id.in_(employee_ids))
                .group_by(PerformanceReview.employee_id)
                .having(func.avg(cast(PerformanceReview.rating, Float)) >= 4)
                .subquery()
            )
        )
        or 0
    )

    return {
        "employees": db.scalar(select(func.count()).select_from(employee_query)) or 0,
        "reviews": review_stats.reviews or 0,
        "average_rating": round(as_float(review_stats.avg_rating), 2),
        "high_performers": high_performers,
        "skill_assessments": skill_stats.skills or 0,
        "skill_gaps": skill_stats.skill_gaps or 0,
        "average_skill_level": round(as_float(skill_stats.avg_skill_level), 2),
        "training_completion_percent": percent(completed_training, total_training),
        "development_completion_percent": percent(completed_plans, total_plans),
    }


@router.get("/high-performers")
def high_performers(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=5, ge=1, le=50),
    department: int | None = Query(default=None, ge=1),
    employee: int | None = Query(default=None, ge=1),
    rating: float | None = Query(default=4, ge=1, le=5),
    db: Session = Depends(get_db),
    user: dict = Depends(current_user),
):
    init_schema()
    reviews = review_average_subquery(rating)
    plans = completed_plans_subquery()
    training = completed_training_subquery()
    completed_training_count = func.coalesce(training.c.completed_training, 0).label("completed_training")

    query = (
        select(
            Employee.id,
            Employee.first_name,
            Employee.last_name,
            Employee.title,
            Employee.career_level,
            reviews.c.avg_rating,
            reviews.c.review_count,
            func.coalesce(plans.c.completed_plans, 0).label("completed_plans"),
            completed_training_count,
        )
        .join(reviews, reviews.c.employee_id == Employee.id)
        .outerjoin(plans, plans.c.employee_id == Employee.id)
        .outerjoin(training, training.c.employee_id == Employee.id)
    )
    query = apply_employee_filters(apply_employee_scope(query, user), department, employee)
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows = db.execute(
        query.order_by(desc(reviews.c.avg_rating), desc(completed_training_count))
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    return {
        "items": [
            {
                "employee_id": row.id,
                "name": f"{row.first_name} {row.last_name}",
                "title": row.title,
                "career_level": row.career_level,
                "average_rating": round(as_float(row.avg_rating), 2),
                "review_count": row.review_count,
                "completed_plans": row.completed_plans,
                "completed_training": row.completed_training,
            }
            for row in rows
        ],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.get("/skill-gaps")
def skill_gap_analysis(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=5, ge=1, le=50),
    department: int | None = Query(default=None, ge=1),
    employee: int | None = Query(default=None, ge=1),
    skill_level: int | None = Query(default=None, ge=1, le=4),
    db: Session = Depends(get_db),
    user: dict = Depends(current_user),
):
    init_schema()
    total_competencies = db.scalar(select(func.count(Competency.id))) or 0
    assigned = (
        select(EmployeeSkill.employee_id, func.count(EmployeeSkill.id).label("assigned_count"))
        .group_by(EmployeeSkill.employee_id)
        .subquery()
    )

    gap_query = select(
        EmployeeSkill.employee_id,
        func.count(EmployeeSkill.id).label("gap_count"),
        func.sum(case((EmployeeSkill.target_level - EmployeeSkill.current_level >= 2, 1), else_=0)).label("critical_gaps"),
    ).where(EmployeeSkill.current_level < EmployeeSkill.target_level)
    if skill_level:
        gap_query = gap_query.where(EmployeeSkill.current_level <= skill_level)
    gaps = gap_query.group_by(EmployeeSkill.employee_id).subquery()

    missing_count = (literal(total_competencies) - func.coalesce(assigned.c.assigned_count, 0)).label("missing_competencies")
    gap_count = func.coalesce(gaps.c.gap_count, 0).label("gap_count")
    critical_gap_count = func.coalesce(gaps.c.critical_gaps, 0).label("critical_gaps")
    query = (
        select(
            Employee.id,
            Employee.first_name,
            Employee.last_name,
            Employee.title,
            gap_count,
            critical_gap_count,
            missing_count,
        )
        .outerjoin(gaps, gaps.c.employee_id == Employee.id)
        .outerjoin(assigned, assigned.c.employee_id == Employee.id)
        .where((func.coalesce(gaps.c.gap_count, 0) > 0) | (missing_count > 0))
    )
    query = apply_employee_filters(apply_employee_scope(query, user), department, employee)
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows = db.execute(
        query.order_by(desc(critical_gap_count), desc(gap_count), desc(missing_count))
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    return {
        "items": [
            {
                "employee_id": row.id,
                "name": f"{row.first_name} {row.last_name}",
                "title": row.title,
                "gap_count": row.gap_count,
                "critical_gaps": row.critical_gaps,
                "missing_competencies": row.missing_competencies,
            }
            for row in rows
        ],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.get("/promotion-readiness")
def promotion_readiness(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=5, ge=1, le=50),
    department: int | None = Query(default=None, ge=1),
    employee: int | None = Query(default=None, ge=1),
    rating: float | None = Query(default=None, ge=1, le=5),
    db: Session = Depends(get_db),
    user: dict = Depends(current_user),
):
    init_schema()
    reviews = review_average_subquery(rating)
    skills = skill_summary_subquery()
    training = completed_training_subquery()
    plans = (
        select(
            DevelopmentPlan.employee_id.label("employee_id"),
            func.avg(DevelopmentPlan.progress_percent).label("avg_progress"),
            func.count(DevelopmentPlan.id).filter(DevelopmentPlan.status == "completed").label("completed_plans"),
        )
        .group_by(DevelopmentPlan.employee_id)
        .subquery()
    )

    # Readiness favors sustained ratings, stronger competency levels, completed training, and active development progress.
    score = (
        (func.coalesce(reviews.c.avg_rating, 0) / 5 * 40)
        + (func.coalesce(skills.c.avg_skill_level, 0) / 4 * 25)
        + case((func.coalesce(training.c.completed_training, 0) >= 3, 15), else_=func.coalesce(training.c.completed_training, 0) * 5)
        + (func.coalesce(plans.c.avg_progress, 0) / 100 * 20)
        - (func.coalesce(skills.c.gap_count, 0) * 3)
    ).label("readiness_score")

    query = (
        select(
            Employee.id,
            Employee.first_name,
            Employee.last_name,
            Employee.title,
            Employee.career_level,
            reviews.c.avg_rating,
            func.coalesce(skills.c.avg_skill_level, 0).label("avg_skill_level"),
            func.coalesce(skills.c.gap_count, 0).label("skill_gaps"),
            func.coalesce(training.c.completed_training, 0).label("completed_training"),
            func.coalesce(plans.c.avg_progress, 0).label("development_progress"),
            func.coalesce(plans.c.completed_plans, 0).label("completed_plans"),
            score,
        )
        .outerjoin(reviews, reviews.c.employee_id == Employee.id)
        .outerjoin(skills, skills.c.employee_id == Employee.id)
        .outerjoin(training, training.c.employee_id == Employee.id)
        .outerjoin(plans, plans.c.employee_id == Employee.id)
    )
    query = apply_employee_filters(apply_employee_scope(query, user), department, employee)
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows = db.execute(
        query.order_by(desc(score))
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    return {
        "items": [
            {
                "employee_id": row.id,
                "name": f"{row.first_name} {row.last_name}",
                "title": row.title,
                "career_level": row.career_level,
                "readiness_score": round(as_float(row.readiness_score), 1),
                "average_rating": round(as_float(row.avg_rating), 2),
                "average_skill_level": round(as_float(row.avg_skill_level), 2),
                "skill_gaps": row.skill_gaps,
                "completed_training": row.completed_training,
                "completed_plans": row.completed_plans,
                "development_progress": round(as_float(row.development_progress), 1),
            }
            for row in rows
        ],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.get("/training-completion")
def training_completion(
    department: int | None = Query(default=None, ge=1),
    employee: int | None = Query(default=None, ge=1),
    db: Session = Depends(get_db),
    user: dict = Depends(current_user),
):
    init_schema()
    employee_query = apply_employee_filters(apply_employee_scope(select(Employee.id), user), department, employee).subquery()
    employee_ids = select(employee_query.c.id)
    rows = db.execute(
        select(TrainingRecord.status, func.count(TrainingRecord.id))
        .where(TrainingRecord.employee_id.in_(employee_ids))
        .group_by(TrainingRecord.status)
    ).all()
    by_status = {status: count for status, count in rows}
    total = sum(by_status.values())
    overdue = (
        db.scalar(
            select(func.count(TrainingRecord.id)).where(
                TrainingRecord.employee_id.in_(employee_ids),
                TrainingRecord.due_date < date.today(),
                TrainingRecord.status != "completed",
            )
        )
        or 0
    )
    completed = by_status.get("completed", 0)
    return {
        "total": total,
        "completed": completed,
        "pending": by_status.get("planned", 0) + by_status.get("in_progress", 0),
        "overdue": overdue,
        "completion_percent": percent(completed, total),
        "by_status": by_status,
    }


@router.get("/rating-distribution")
def rating_distribution(
    department: int | None = Query(default=None, ge=1),
    employee: int | None = Query(default=None, ge=1),
    rating: float | None = Query(default=None, ge=1, le=5),
    db: Session = Depends(get_db),
    user: dict = Depends(current_user),
):
    init_schema()
    query = (
        select(PerformanceReview.rating, func.count(PerformanceReview.id).label("rating_count"))
        .join(Employee, Employee.id == PerformanceReview.employee_id)
        .group_by(PerformanceReview.rating)
    )
    query = apply_employee_filters(apply_employee_scope(query, user), department, employee)
    if rating:
        query = query.where(PerformanceReview.rating >= rating)
    rows = db.execute(query.order_by(PerformanceReview.rating)).all()
    return {
        "items": [
            {"rating": as_float(row.rating), "count": row.rating_count}
            for row in rows
        ]
    }


@router.get("/skill-distribution")
def skill_distribution(
    department: int | None = Query(default=None, ge=1),
    employee: int | None = Query(default=None, ge=1),
    skill_level: int | None = Query(default=None, ge=1, le=4),
    db: Session = Depends(get_db),
    user: dict = Depends(current_user),
):
    init_schema()
    query = (
        select(
            Competency.name,
            Competency.category,
            EmployeeSkill.current_level,
            func.count(EmployeeSkill.id).label("employee_count"),
        )
        .join(EmployeeSkill, EmployeeSkill.competency_id == Competency.id)
        .join(Employee, Employee.id == EmployeeSkill.employee_id)
        .group_by(Competency.name, Competency.category, EmployeeSkill.current_level)
    )
    query = apply_employee_filters(apply_employee_scope(query, user), department, employee)
    if skill_level:
        query = query.where(EmployeeSkill.current_level == skill_level)
    rows = db.execute(query.order_by(Competency.category, Competency.name, EmployeeSkill.current_level)).all()
    return {
        "items": [
            {
                "competency": row.name,
                "category": row.category,
                "level": row.current_level,
                "employee_count": row.employee_count,
            }
            for row in rows
        ]
    }


@router.get("/development-completion")
def development_completion(
    department: int | None = Query(default=None, ge=1),
    employee: int | None = Query(default=None, ge=1),
    db: Session = Depends(get_db),
    user: dict = Depends(current_user),
):
    init_schema()
    employee_query = apply_employee_filters(apply_employee_scope(select(Employee.id), user), department, employee).subquery()
    employee_ids = select(employee_query.c.id)
    rows = db.execute(
        select(DevelopmentPlan.status, func.count(DevelopmentPlan.id), func.avg(DevelopmentPlan.progress_percent))
        .where(DevelopmentPlan.employee_id.in_(employee_ids))
        .group_by(DevelopmentPlan.status)
    ).all()
    by_status = {status: count for status, count, _progress in rows}
    total = sum(by_status.values())
    completed = by_status.get("completed", 0)
    delayed = (
        db.scalar(
            select(func.count(DevelopmentPlan.id)).where(
                DevelopmentPlan.employee_id.in_(employee_ids),
                DevelopmentPlan.target_date < date.today(),
                DevelopmentPlan.status.not_in(["completed", "cancelled"]),
            )
        )
        or 0
    )
    avg_progress = db.scalar(
        select(func.avg(DevelopmentPlan.progress_percent)).where(DevelopmentPlan.employee_id.in_(employee_ids))
    )
    return {
        "total": total,
        "completed": completed,
        "in_progress": by_status.get("active", 0) + by_status.get("paused", 0),
        "delayed": delayed,
        "completion_percent": percent(completed, total),
        "average_progress": round(as_float(avg_progress), 1),
        "by_status": by_status,
    }


@router.get("/growth-summary")
def growth_summary(
    department: int | None = Query(default=None, ge=1),
    employee: int | None = Query(default=None, ge=1),
    db: Session = Depends(get_db),
    user: dict = Depends(current_user),
):
    init_schema()
    employee_query = apply_employee_filters(apply_employee_scope(select(Employee.id), user), department, employee).subquery()
    employee_ids = select(employee_query.c.id)
    avg_rating = db.scalar(
        select(func.avg(cast(PerformanceReview.rating, Float))).where(PerformanceReview.employee_id.in_(employee_ids))
    )
    avg_skill = db.scalar(select(func.avg(EmployeeSkill.current_level)).where(EmployeeSkill.employee_id.in_(employee_ids)))
    avg_plan_progress = db.scalar(
        select(func.avg(DevelopmentPlan.progress_percent)).where(DevelopmentPlan.employee_id.in_(employee_ids))
    )
    training_completed = (
        db.scalar(
            select(func.count(TrainingRecord.id)).where(
                TrainingRecord.employee_id.in_(employee_ids),
                TrainingRecord.status == "completed",
            )
        )
        or 0
    )
    return {
        "average_rating": round(as_float(avg_rating), 2),
        "average_skill_level": round(as_float(avg_skill), 2),
        "average_development_progress": round(as_float(avg_plan_progress), 1),
        "completed_training": training_completed,
    }


@router.get("/attrition-risk")
def attrition_risk(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=5, ge=1, le=50),
    department: int | None = Query(default=None, ge=1),
    employee: int | None = Query(default=None, ge=1),
    db: Session = Depends(get_db),
    user: dict = Depends(current_user),
):
    init_schema()
    risks = attrition_risk_subquery()
    query = (
        select(
            Employee.id,
            Employee.first_name,
            Employee.last_name,
            Employee.title,
            Employee.career_level,
            risks.c.avg_rating,
            risks.c.low_review_count,
            risks.c.overdue_training,
            risks.c.incomplete_plans,
            risks.c.delayed_plans,
            risks.c.avg_skill_level,
            risks.c.skill_gaps,
            risks.c.risk_score,
        )
        .join(risks, risks.c.employee_id == Employee.id)
    )
    query = apply_employee_filters(apply_employee_scope(query, user), department, employee)
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows = db.execute(
        query.order_by(desc(risks.c.risk_score), Employee.last_name, Employee.id)
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    scoped_employees = apply_employee_filters(apply_employee_scope(select(Employee.id), user), department, employee).subquery()
    all_scores = db.execute(
        select(risks.c.risk_score)
        .select_from(scoped_employees)
        .join(risks, risks.c.employee_id == scoped_employees.c.id)
    ).all()
    counts = {"Low Risk": 0, "Medium Risk": 0, "High Risk": 0}
    for row in all_scores:
        counts[attrition_risk_level(as_float(row.risk_score))] += 1

    return {
        "items": [
            {
                "employee_id": row.id,
                "name": f"{row.first_name} {row.last_name}",
                "title": row.title,
                "career_level": row.career_level,
                "risk_score": round(as_float(row.risk_score), 1),
                "risk_level": attrition_risk_level(as_float(row.risk_score)),
                "average_rating": round(as_float(row.avg_rating), 2),
                "average_skill_level": round(as_float(row.avg_skill_level), 2),
                "overdue_training": row.overdue_training,
                "incomplete_plans": row.incomplete_plans,
                "skill_gaps": row.skill_gaps,
                "factors": attrition_risk_factors(row),
            }
            for row in rows
        ],
        "summary": counts,
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.get("/project-outcomes")
def project_outcomes(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=5, ge=1, le=50),
    department: int | None = Query(default=None, ge=1),
    db: Session = Depends(get_db),
    user: dict = Depends(current_user),
):
    init_schema()
    review_avg = (
        select(
            PerformanceReview.employee_id.label("employee_id"),
            func.avg(cast(PerformanceReview.rating, Float)).label("avg_rating"),
        )
        .group_by(PerformanceReview.employee_id)
        .subquery()
    )
    team = (
        select(
            EmployeeProject.project_id.label("project_id"),
            func.count(EmployeeProject.employee_id).label("team_size"),
            func.avg(review_avg.c.avg_rating).label("team_avg_rating"),
        )
        .outerjoin(review_avg, review_avg.c.employee_id == EmployeeProject.employee_id)
        .group_by(EmployeeProject.project_id)
        .subquery()
    )
    query = (
        select(
            Project.id,
            Project.name,
            Project.status,
            Project.delivery_status,
            Project.project_performance_score,
            Project.completion_percentage,
            Project.team_performance_score,
            Department.name.label("department_name"),
            Employee.first_name,
            Employee.last_name,
            func.coalesce(team.c.team_size, 0).label("team_size"),
            func.coalesce(team.c.team_avg_rating, 0).label("team_avg_rating"),
        )
        .outerjoin(Department, Department.id == Project.department_id)
        .outerjoin(Employee, Employee.id == Project.manager_id)
        .outerjoin(team, team.c.project_id == Project.id)
        .where(Project.id.in_(scoped_project_ids(user)))
    )
    if department:
        query = query.where(Project.department_id == department)

    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows = db.execute(
        query.order_by(desc(Project.project_performance_score), desc(Project.completion_percentage))
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    all_rows = db.execute(query).all()
    avg_rating = sum(as_float(row.team_avg_rating) for row in all_rows) / len(all_rows) if all_rows else 0
    avg_outcome = sum(as_float(row.project_performance_score) for row in all_rows) / len(all_rows) if all_rows else 0

    return {
        "items": [
            {
                "project_id": row.id,
                "project_name": row.name,
                "department": row.department_name,
                "manager": f"{row.first_name} {row.last_name}" if row.first_name else None,
                "status": row.status,
                "delivery_status": row.delivery_status,
                "project_performance_score": round(as_float(row.project_performance_score), 1),
                "completion_percentage": row.completion_percentage,
                "team_performance_score": round(as_float(row.team_performance_score), 1),
                "team_average_rating": round(as_float(row.team_avg_rating), 2),
                "team_size": row.team_size,
            }
            for row in rows
        ],
        "summary": {
            "projects": total,
            "average_team_rating": round(avg_rating, 2),
            "average_project_score": round(avg_outcome, 1),
            "correlation_signal": "positive" if avg_rating >= 3.5 and avg_outcome >= 75 else "watchlist",
        },
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.get("/team-productivity")
def team_productivity(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=5, ge=1, le=50),
    department: int | None = Query(default=None, ge=1),
    db: Session = Depends(get_db),
    user: dict = Depends(current_user),
):
    init_schema()
    team_size = (
        select(EmployeeProject.project_id, func.count(EmployeeProject.id).label("team_size"))
        .group_by(EmployeeProject.project_id)
        .subquery()
    )
    productivity_score = (
        (Project.project_performance_score * 0.45)
        + (Project.team_performance_score * 0.35)
        + (Project.completion_percentage * 0.20)
    ).label("productivity_score")
    query = (
        select(
            Project.id,
            Project.name,
            Project.delivery_status,
            Project.project_performance_score,
            Project.completion_percentage,
            Project.team_performance_score,
            Department.name.label("department_name"),
            func.coalesce(team_size.c.team_size, 0).label("team_size"),
            productivity_score,
        )
        .outerjoin(Department, Department.id == Project.department_id)
        .outerjoin(team_size, team_size.c.project_id == Project.id)
        .where(Project.id.in_(scoped_project_ids(user)))
    )
    if department:
        query = query.where(Project.department_id == department)
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows = db.execute(
        query.order_by(desc(productivity_score))
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    by_delivery = db.execute(
        select(Project.delivery_status, func.count(Project.id))
        .where(Project.id.in_(scoped_project_ids(user)))
        .group_by(Project.delivery_status)
    ).all()

    return {
        "items": [
            {
                "project_id": row.id,
                "project_name": row.name,
                "department": row.department_name,
                "delivery_status": row.delivery_status,
                "project_success_score": round(as_float(row.project_performance_score), 1),
                "completion_percentage": row.completion_percentage,
                "team_performance_score": round(as_float(row.team_performance_score), 1),
                "team_size": row.team_size,
                "productivity_score": round(as_float(row.productivity_score), 1),
            }
            for row in rows
        ],
        "summary": {
            "projects": total,
            "by_delivery_status": {status: count for status, count in by_delivery},
            "average_completion": round(as_float(db.scalar(select(func.avg(Project.completion_percentage)).where(Project.id.in_(scoped_project_ids(user))))), 1),
        },
        "total": total,
        "page": page,
        "page_size": page_size,
    }
