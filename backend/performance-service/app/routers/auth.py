from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel

from app.core.security import create_access_token, verify_password
from app.db import cursor, init_schema

router = APIRouter(prefix="/auth", tags=["auth"])


class LoginRequest(BaseModel):
    email: str
    password: str


@router.post("/login")
def login(payload: LoginRequest):
    init_schema()
    with cursor() as cur:
        cur.execute(
            """
            SELECT u.email, u.password_hash, u.password_salt, u.role, u.employee_id,
                   e.first_name, e.last_name, e.title
            FROM users u
            LEFT JOIN employees e ON e.id = u.employee_id
            WHERE u.email = %s AND u.is_active = true;
            """,
            (payload.email,),
        )
        user = cur.fetchone()

    if not user or not verify_password(payload.password, user["password_salt"], user["password_hash"]):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")

    token = create_access_token(user["email"], user["role"], user["employee_id"])
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "email": user["email"],
            "role": user["role"],
            "employee_id": user["employee_id"],
            "name": f"{user['first_name']} {user['last_name']}",
            "title": user["title"],
        },
    }
