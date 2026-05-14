from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


VALID_EMPLOYEE_STATUSES = {"active", "inactive", "on_leave"}
VALID_REVIEW_STATUSES = {"draft", "submitted", "final"}
VALID_SKILL_LEVELS = {1, 2, 3, 4}
VALID_PLAN_STATUSES = {"active", "completed", "paused", "cancelled"}
VALID_TRAINING_STATUSES = {"planned", "in_progress", "completed", "cancelled"}
VALID_PROJECT_STATUSES = {"active", "completed", "paused", "cancelled"}
VALID_DELIVERY_STATUSES = {"on_track", "at_risk", "delayed", "delivered"}


class EmployeeBase(BaseModel):
    employee_number: str = Field(min_length=2, max_length=40)
    first_name: str = Field(min_length=1, max_length=80)
    last_name: str = Field(min_length=1, max_length=80)
    email: str = Field(min_length=5, max_length=255)
    title: str = Field(min_length=1, max_length=120)
    department_id: int | None = None
    manager_id: int | None = None
    career_level: str | None = Field(default=None, max_length=80)
    hire_date: date | None = None
    status: str = "active"

    @field_validator("employee_number", "first_name", "last_name", "email", "title", "career_level", mode="before")
    @classmethod
    def strip_text(cls, value):
        return value.strip() if isinstance(value, str) else value

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        if "@" not in value or "." not in value.rsplit("@", 1)[-1]:
            raise ValueError("Enter a valid email address")
        return value.lower()

    @field_validator("status")
    @classmethod
    def validate_status(cls, value: str) -> str:
        normalized = value.strip().lower()
        if normalized not in VALID_EMPLOYEE_STATUSES:
            raise ValueError("Status must be active, inactive, or on_leave")
        return normalized


class EmployeeCreate(EmployeeBase):
    pass


class EmployeeUpdate(BaseModel):
    employee_number: str | None = Field(default=None, min_length=2, max_length=40)
    first_name: str | None = Field(default=None, min_length=1, max_length=80)
    last_name: str | None = Field(default=None, min_length=1, max_length=80)
    email: str | None = Field(default=None, min_length=5, max_length=255)
    title: str | None = Field(default=None, min_length=1, max_length=120)
    department_id: int | None = None
    manager_id: int | None = None
    career_level: str | None = Field(default=None, max_length=80)
    hire_date: date | None = None
    status: str | None = None

    @field_validator("employee_number", "first_name", "last_name", "email", "title", "career_level", mode="before")
    @classmethod
    def strip_text(cls, value):
        return value.strip() if isinstance(value, str) else value

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str | None) -> str | None:
        if value is None:
            return value
        if "@" not in value or "." not in value.rsplit("@", 1)[-1]:
            raise ValueError("Enter a valid email address")
        return value.lower()

    @field_validator("status")
    @classmethod
    def validate_status(cls, value: str | None) -> str | None:
        if value is None:
            return value
        normalized = value.strip().lower()
        if normalized not in VALID_EMPLOYEE_STATUSES:
            raise ValueError("Status must be active, inactive, or on_leave")
        return normalized


class EmployeeResponse(EmployeeBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime


class EmployeeListResponse(BaseModel):
    items: list[EmployeeResponse]
    total: int
    page: int
    page_size: int


class PerformanceReviewBase(BaseModel):
    employee_id: int = Field(gt=0)
    reviewer_id: int | None = Field(default=None, gt=0)
    review_period: str = Field(min_length=3, max_length=80)
    rating: float = Field(ge=1, le=5)
    strengths: str | None = Field(default=None, max_length=2000)
    improvement_areas: str | None = Field(default=None, max_length=2000)
    status: str = "draft"
    reviewed_at: date | None = None

    @field_validator("review_period", "strengths", "improvement_areas", mode="before")
    @classmethod
    def strip_review_text(cls, value):
        return value.strip() if isinstance(value, str) else value

    @field_validator("status")
    @classmethod
    def validate_review_status(cls, value: str) -> str:
        normalized = value.strip().lower()
        if normalized not in VALID_REVIEW_STATUSES:
            raise ValueError("Status must be draft, submitted, or final")
        return normalized


class PerformanceReviewCreate(PerformanceReviewBase):
    pass


class PerformanceReviewUpdate(BaseModel):
    employee_id: int | None = Field(default=None, gt=0)
    reviewer_id: int | None = Field(default=None, gt=0)
    review_period: str | None = Field(default=None, min_length=3, max_length=80)
    rating: float | None = Field(default=None, ge=1, le=5)
    strengths: str | None = Field(default=None, max_length=2000)
    improvement_areas: str | None = Field(default=None, max_length=2000)
    status: str | None = None
    reviewed_at: date | None = None

    @field_validator("review_period", "strengths", "improvement_areas", mode="before")
    @classmethod
    def strip_review_text(cls, value):
        return value.strip() if isinstance(value, str) else value

    @field_validator("status")
    @classmethod
    def validate_review_status(cls, value: str | None) -> str | None:
        if value is None:
            return value
        normalized = value.strip().lower()
        if normalized not in VALID_REVIEW_STATUSES:
            raise ValueError("Status must be draft, submitted, or final")
        return normalized


class PerformanceReviewResponse(PerformanceReviewBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime


class PerformanceReviewListResponse(BaseModel):
    items: list[PerformanceReviewResponse]
    total: int
    page: int
    page_size: int


class CompetencyBase(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    category: str = Field(min_length=2, max_length=80)
    description: str | None = Field(default=None, max_length=2000)
    target_level: int = Field(ge=1, le=4)

    @field_validator("name", "category", "description", mode="before")
    @classmethod
    def strip_competency_text(cls, value):
        return value.strip() if isinstance(value, str) else value

    @field_validator("target_level")
    @classmethod
    def validate_competency_level(cls, value: int) -> int:
        if value not in VALID_SKILL_LEVELS:
            raise ValueError("Skill level must be Beginner, Intermediate, Advanced, or Expert")
        return value


class CompetencyCreate(CompetencyBase):
    pass


class CompetencyUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    category: str | None = Field(default=None, min_length=2, max_length=80)
    description: str | None = Field(default=None, max_length=2000)
    target_level: int | None = Field(default=None, ge=1, le=4)

    @field_validator("name", "category", "description", mode="before")
    @classmethod
    def strip_competency_text(cls, value):
        return value.strip() if isinstance(value, str) else value

    @field_validator("target_level")
    @classmethod
    def validate_competency_level(cls, value: int | None) -> int | None:
        if value is not None and value not in VALID_SKILL_LEVELS:
            raise ValueError("Skill level must be Beginner, Intermediate, Advanced, or Expert")
        return value


class CompetencyResponse(CompetencyBase):
    model_config = ConfigDict(from_attributes=True)

    id: int


class CompetencyListResponse(BaseModel):
    items: list[CompetencyResponse]
    total: int
    page: int
    page_size: int


class EmployeeSkillBase(BaseModel):
    employee_id: int = Field(gt=0)
    competency_id: int = Field(gt=0)
    current_level: int = Field(ge=1, le=4)
    target_level: int = Field(ge=1, le=4)
    assessed_at: date | None = None

    @field_validator("current_level", "target_level")
    @classmethod
    def validate_skill_level(cls, value: int) -> int:
        if value not in VALID_SKILL_LEVELS:
            raise ValueError("Skill level must be Beginner, Intermediate, Advanced, or Expert")
        return value


class EmployeeSkillCreate(EmployeeSkillBase):
    pass


class EmployeeSkillUpdate(BaseModel):
    current_level: int | None = Field(default=None, ge=1, le=4)
    target_level: int | None = Field(default=None, ge=1, le=4)
    assessed_at: date | None = None

    @field_validator("current_level", "target_level")
    @classmethod
    def validate_skill_level(cls, value: int | None) -> int | None:
        if value is not None and value not in VALID_SKILL_LEVELS:
            raise ValueError("Skill level must be Beginner, Intermediate, Advanced, or Expert")
        return value


class EmployeeSkillResponse(EmployeeSkillBase):
    model_config = ConfigDict(from_attributes=True)

    id: int


class EmployeeSkillListResponse(BaseModel):
    items: list[EmployeeSkillResponse]
    total: int
    page: int
    page_size: int


class DevelopmentPlanBase(BaseModel):
    employee_id: int = Field(gt=0)
    title: str = Field(min_length=2, max_length=160)
    career_goal: str | None = Field(default=None, max_length=2000)
    status: str = "active"
    start_date: date | None = None
    target_date: date | None = None
    progress_percent: int = Field(default=0, ge=0, le=100)
    completed_at: date | None = None

    @field_validator("title", "career_goal", mode="before")
    @classmethod
    def strip_plan_text(cls, value):
        return value.strip() if isinstance(value, str) else value

    @field_validator("status")
    @classmethod
    def validate_plan_status(cls, value: str) -> str:
        normalized = value.strip().lower()
        if normalized not in VALID_PLAN_STATUSES:
            raise ValueError("Status must be active, completed, paused, or cancelled")
        return normalized


class DevelopmentPlanCreate(DevelopmentPlanBase):
    pass


class DevelopmentPlanUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=160)
    career_goal: str | None = Field(default=None, max_length=2000)
    status: str | None = None
    start_date: date | None = None
    target_date: date | None = None
    progress_percent: int | None = Field(default=None, ge=0, le=100)
    completed_at: date | None = None

    @field_validator("title", "career_goal", mode="before")
    @classmethod
    def strip_plan_text(cls, value):
        return value.strip() if isinstance(value, str) else value

    @field_validator("status")
    @classmethod
    def validate_plan_status(cls, value: str | None) -> str | None:
        if value is None:
            return value
        normalized = value.strip().lower()
        if normalized not in VALID_PLAN_STATUSES:
            raise ValueError("Status must be active, completed, paused, or cancelled")
        return normalized


class DevelopmentPlanResponse(DevelopmentPlanBase):
    model_config = ConfigDict(from_attributes=True)

    id: int


class DevelopmentPlanListResponse(BaseModel):
    items: list[DevelopmentPlanResponse]
    total: int
    page: int
    page_size: int


class TrainingRecordBase(BaseModel):
    employee_id: int = Field(gt=0)
    course_id: int = Field(gt=0)
    status: str = "planned"
    due_date: date | None = None
    completed_at: date | None = None
    score: float | None = Field(default=None, ge=0, le=100)
    notes: str | None = Field(default=None, max_length=2000)

    @field_validator("notes", mode="before")
    @classmethod
    def strip_training_text(cls, value):
        return value.strip() if isinstance(value, str) else value

    @field_validator("status")
    @classmethod
    def validate_training_status(cls, value: str) -> str:
        normalized = value.strip().lower()
        if normalized not in VALID_TRAINING_STATUSES:
            raise ValueError("Status must be planned, in_progress, completed, or cancelled")
        return normalized


class TrainingRecordCreate(TrainingRecordBase):
    pass


class TrainingRecordUpdate(BaseModel):
    course_id: int | None = Field(default=None, gt=0)
    status: str | None = None
    due_date: date | None = None
    completed_at: date | None = None
    score: float | None = Field(default=None, ge=0, le=100)
    notes: str | None = Field(default=None, max_length=2000)

    @field_validator("notes", mode="before")
    @classmethod
    def strip_training_text(cls, value):
        return value.strip() if isinstance(value, str) else value

    @field_validator("status")
    @classmethod
    def validate_training_status(cls, value: str | None) -> str | None:
        if value is None:
            return value
        normalized = value.strip().lower()
        if normalized not in VALID_TRAINING_STATUSES:
            raise ValueError("Status must be planned, in_progress, completed, or cancelled")
        return normalized


class TrainingRecordResponse(TrainingRecordBase):
    model_config = ConfigDict(from_attributes=True)

    id: int


class TrainingRecordListResponse(BaseModel):
    items: list[TrainingRecordResponse]
    total: int
    page: int
    page_size: int


class ProjectResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    department_id: int | None = None
    manager_id: int | None = None
    status: str
    delivery_status: str
    start_date: date | None = None
    end_date: date | None = None
    project_performance_score: float
    completion_percentage: int
    team_performance_score: float
    department_name: str | None = None
    manager_name: str | None = None
    team_size: int = 0


class ProjectListResponse(BaseModel):
    items: list[ProjectResponse]
    total: int
    page: int
    page_size: int


class EmployeeProjectResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    employee_id: int
    project_id: int
    allocation_percent: int
    role: str | None = None
    employee_name: str | None = None
    project_name: str | None = None
