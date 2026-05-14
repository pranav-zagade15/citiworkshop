from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.db import init_schema
from app.dependencies import current_user, require_roles
from app.models import Employee, PerformanceReview
from app.schemas import (
    PerformanceReviewCreate,
    PerformanceReviewListResponse,
    PerformanceReviewResponse,
    PerformanceReviewUpdate,
)

router = APIRouter(prefix="/performance-reviews", tags=["performance-reviews"])


def get_review_or_404(db: Session, review_id: int) -> PerformanceReview:
    review = db.get(PerformanceReview, review_id)
    if review is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Performance review not found")
    return review


def employee_exists(db: Session, employee_id: int | None, field_name: str) -> None:
    if employee_id is None:
        return
    if db.get(Employee, employee_id) is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"{field_name} does not exist")


def can_access_review(user: dict, review: PerformanceReview) -> bool:
    if user["role"] == "hr_admin":
        return True
    if user.get("employee_id") == review.employee_id:
        return True
    if user["role"] == "manager":
        if user.get("employee_id") == review.reviewer_id:
            return True
        return review.employee is not None and review.employee.manager_id == user.get("employee_id")
    return False


def can_manage_review(user: dict, review: PerformanceReview) -> bool:
    if user["role"] == "hr_admin":
        return True
    if user["role"] != "manager":
        return False
    return user.get("employee_id") in {review.reviewer_id, review.employee.manager_id if review.employee else None}


def validate_review_payload(employee_id: int, reviewer_id: int | None, reviewed_at: date | None, review_status: str) -> None:
    if reviewer_id and employee_id == reviewer_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Reviewer cannot review themselves")
    if review_status == "final" and reviewed_at is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Final reviews require a reviewed date")


def persist_review(db: Session, review: PerformanceReview) -> PerformanceReview:
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid employee or reviewer reference") from exc
    db.refresh(review)
    return review


@router.post("", response_model=PerformanceReviewResponse, status_code=status.HTTP_201_CREATED)
def create_review(
    payload: PerformanceReviewCreate,
    db: Session = Depends(get_db),
    user: dict = Depends(require_roles("manager", "hr_admin")),
):
    init_schema()
    employee_exists(db, payload.employee_id, "Employee")
    employee_exists(db, payload.reviewer_id, "Reviewer")

    reviewer_id = payload.reviewer_id or user.get("employee_id")
    validate_review_payload(payload.employee_id, reviewer_id, payload.reviewed_at, payload.status)

    review = PerformanceReview(**payload.model_dump(exclude={"reviewer_id"}), reviewer_id=reviewer_id)
    db.add(review)
    db.flush()

    if not can_manage_review(user, review):
        db.rollback()
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient role")

    return persist_review(db, review)


@router.get("", response_model=PerformanceReviewListResponse)
def list_reviews(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
    employee_id: int | None = Query(default=None, ge=1),
    reviewer_id: int | None = Query(default=None, ge=1),
    rating: float | None = Query(default=None, ge=1, le=5),
    review_period: str | None = Query(default=None, max_length=80),
    db: Session = Depends(get_db),
    user: dict = Depends(current_user),
):
    init_schema()
    query = select(PerformanceReview).join(Employee, PerformanceReview.employee_id == Employee.id)

    if user["role"] == "employee":
        query = query.where(PerformanceReview.employee_id == user.get("employee_id"))
    elif user["role"] == "manager":
        query = query.where(
            (PerformanceReview.reviewer_id == user.get("employee_id"))
            | (Employee.manager_id == user.get("employee_id"))
        )

    if employee_id:
        query = query.where(PerformanceReview.employee_id == employee_id)
    if reviewer_id:
        query = query.where(PerformanceReview.reviewer_id == reviewer_id)
    if rating:
        query = query.where(PerformanceReview.rating == rating)
    if review_period:
        query = query.where(func.lower(PerformanceReview.review_period).like(f"%{review_period.strip().lower()}%"))

    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    items = db.scalars(
        query.order_by(PerformanceReview.reviewed_at.desc().nullslast(), PerformanceReview.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    return PerformanceReviewListResponse(items=items, total=total, page=page, page_size=page_size)


@router.get("/{review_id}", response_model=PerformanceReviewResponse)
def get_review(
    review_id: int,
    db: Session = Depends(get_db),
    user: dict = Depends(current_user),
):
    init_schema()
    review = get_review_or_404(db, review_id)
    if not can_access_review(user, review):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient role")
    return review


@router.put("/{review_id}", response_model=PerformanceReviewResponse)
def update_review(
    review_id: int,
    payload: PerformanceReviewUpdate,
    db: Session = Depends(get_db),
    user: dict = Depends(require_roles("manager", "hr_admin")),
):
    init_schema()
    review = get_review_or_404(db, review_id)
    if not can_manage_review(user, review):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient role")

    updates = payload.model_dump(exclude_unset=True)
    employee_exists(db, updates.get("employee_id"), "Employee")
    employee_exists(db, updates.get("reviewer_id"), "Reviewer")

    next_employee_id = updates.get("employee_id", review.employee_id)
    next_reviewer_id = updates.get("reviewer_id", review.reviewer_id)
    next_reviewed_at = updates.get("reviewed_at", review.reviewed_at)
    next_status = updates.get("status", review.status)
    validate_review_payload(next_employee_id, next_reviewer_id, next_reviewed_at, next_status)

    for field, value in updates.items():
        setattr(review, field, value)

    return persist_review(db, review)


@router.delete("/{review_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_review(
    review_id: int,
    db: Session = Depends(get_db),
    user: dict = Depends(require_roles("manager", "hr_admin")),
):
    init_schema()
    review = get_review_or_404(db, review_id)
    if not can_manage_review(user, review):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient role")

    db.delete(review)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
