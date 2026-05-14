from fastapi import APIRouter, Depends

from app.db import database_summary, init_schema
from app.dependencies import current_user, require_roles

router = APIRouter(prefix="/catalog", tags=["catalog"])


@router.get("/summary")
def summary(user: dict = Depends(current_user)):
    counts = database_summary()
    return {
        "requested_by": {"email": user["sub"], "role": user["role"]},
        "counts": counts,
        "modules": [
            "employees",
            "performance_reviews",
            "development_plans",
            "competencies",
            "training_records",
            "skill_gaps",
        ],
    }


@router.post("/initialize")
def initialize(_user: dict = Depends(require_roles("hr_admin"))):
    init_schema()
    return {"status": "initialized"}
