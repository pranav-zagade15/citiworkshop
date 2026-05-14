from sqlalchemy import Date, DateTime, ForeignKey, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Department(Base):
    __tablename__ = "departments"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)

    employees: Mapped[list["Employee"]] = relationship(back_populates="department", foreign_keys="Employee.department_id")
    projects: Mapped[list["Project"]] = relationship(back_populates="department")


class Employee(Base):
    __tablename__ = "employees"

    id: Mapped[int] = mapped_column(primary_key=True)
    employee_number: Mapped[str] = mapped_column(String(40), unique=True, nullable=False)
    first_name: Mapped[str] = mapped_column(String(80), nullable=False)
    last_name: Mapped[str] = mapped_column(String(80), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    title: Mapped[str] = mapped_column(String(120), nullable=False)
    department_id: Mapped[int | None] = mapped_column(ForeignKey("departments.id"), nullable=True)
    manager_id: Mapped[int | None] = mapped_column(ForeignKey("employees.id"), nullable=True)
    career_level: Mapped[str | None] = mapped_column(String(80), nullable=True)
    hire_date: Mapped[Date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="active")
    created_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    department: Mapped[Department | None] = relationship(back_populates="employees", foreign_keys=[department_id])
    manager: Mapped["Employee | None"] = relationship(remote_side=[id], foreign_keys=[manager_id])
    reviews_received: Mapped[list["PerformanceReview"]] = relationship(
        back_populates="employee",
        foreign_keys="PerformanceReview.employee_id",
    )
    reviews_written: Mapped[list["PerformanceReview"]] = relationship(
        back_populates="reviewer",
        foreign_keys="PerformanceReview.reviewer_id",
    )
    employee_skills: Mapped[list["EmployeeSkill"]] = relationship(
        back_populates="employee",
        cascade="all, delete-orphan",
    )
    development_plans: Mapped[list["DevelopmentPlan"]] = relationship(
        back_populates="employee",
        cascade="all, delete-orphan",
    )
    training_records: Mapped[list["TrainingRecord"]] = relationship(
        back_populates="employee",
        cascade="all, delete-orphan",
    )
    managed_projects: Mapped[list["Project"]] = relationship(back_populates="manager", foreign_keys="Project.manager_id")
    project_assignments: Mapped[list["EmployeeProject"]] = relationship(
        back_populates="employee",
        cascade="all, delete-orphan",
    )


class PerformanceReview(Base):
    __tablename__ = "performance_reviews"

    id: Mapped[int] = mapped_column(primary_key=True)
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.id", ondelete="CASCADE"), nullable=False)
    reviewer_id: Mapped[int | None] = mapped_column(ForeignKey("employees.id"), nullable=True)
    review_period: Mapped[str] = mapped_column(String(80), nullable=False)
    rating: Mapped[float] = mapped_column(Numeric(3, 2), nullable=False)
    strengths: Mapped[str | None] = mapped_column(Text, nullable=True)
    improvement_areas: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="draft")
    reviewed_at: Mapped[Date | None] = mapped_column(Date, nullable=True)
    created_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    employee: Mapped[Employee] = relationship(back_populates="reviews_received", foreign_keys=[employee_id])
    reviewer: Mapped[Employee | None] = relationship(back_populates="reviews_written", foreign_keys=[reviewer_id])


class Competency(Base):
    __tablename__ = "competencies"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    category: Mapped[str] = mapped_column(String(80), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    target_level: Mapped[int] = mapped_column(nullable=False)

    employee_skills: Mapped[list["EmployeeSkill"]] = relationship(
        back_populates="competency",
        cascade="all, delete-orphan",
    )


class EmployeeSkill(Base):
    __tablename__ = "employee_competencies"

    id: Mapped[int] = mapped_column(primary_key=True)
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.id", ondelete="CASCADE"), nullable=False)
    competency_id: Mapped[int] = mapped_column(ForeignKey("competencies.id", ondelete="CASCADE"), nullable=False)
    current_level: Mapped[int] = mapped_column(nullable=False)
    target_level: Mapped[int] = mapped_column(nullable=False)
    assessed_at: Mapped[Date] = mapped_column(Date, nullable=False, server_default=func.current_date())

    employee: Mapped[Employee] = relationship(back_populates="employee_skills")
    competency: Mapped[Competency] = relationship(back_populates="employee_skills")


class DevelopmentPlan(Base):
    __tablename__ = "development_plans"

    id: Mapped[int] = mapped_column(primary_key=True)
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.id", ondelete="CASCADE"), nullable=False)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    career_goal: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="active")
    start_date: Mapped[Date] = mapped_column(Date, nullable=False, server_default=func.current_date())
    target_date: Mapped[Date | None] = mapped_column(Date, nullable=True)
    progress_percent: Mapped[int] = mapped_column(nullable=False, default=0)
    completed_at: Mapped[Date | None] = mapped_column(Date, nullable=True)

    employee: Mapped[Employee] = relationship(back_populates="development_plans")


class TrainingCourse(Base):
    __tablename__ = "training_courses"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(160), unique=True, nullable=False)
    provider: Mapped[str | None] = mapped_column(String(120), nullable=True)
    competency_id: Mapped[int | None] = mapped_column(ForeignKey("competencies.id"), nullable=True)
    hours: Mapped[float | None] = mapped_column(Numeric(5, 2), nullable=True)

    training_records: Mapped[list["TrainingRecord"]] = relationship(back_populates="course")


class TrainingRecord(Base):
    __tablename__ = "training_records"

    id: Mapped[int] = mapped_column(primary_key=True)
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.id", ondelete="CASCADE"), nullable=False)
    course_id: Mapped[int] = mapped_column(ForeignKey("training_courses.id"), nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="planned")
    due_date: Mapped[Date | None] = mapped_column(Date, nullable=True)
    completed_at: Mapped[Date | None] = mapped_column(Date, nullable=True)
    score: Mapped[float | None] = mapped_column(Numeric(5, 2), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    employee: Mapped[Employee] = relationship(back_populates="training_records")
    course: Mapped[TrainingCourse] = relationship(back_populates="training_records")


class Project(Base):
    __tablename__ = "projects"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(160), unique=True, nullable=False)
    department_id: Mapped[int | None] = mapped_column(ForeignKey("departments.id"), nullable=True)
    manager_id: Mapped[int | None] = mapped_column(ForeignKey("employees.id"), nullable=True)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="active")
    delivery_status: Mapped[str] = mapped_column(String(40), nullable=False, default="on_track")
    start_date: Mapped[Date | None] = mapped_column(Date, nullable=True)
    end_date: Mapped[Date | None] = mapped_column(Date, nullable=True)
    project_performance_score: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False, default=0)
    completion_percentage: Mapped[int] = mapped_column(nullable=False, default=0)
    team_performance_score: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False, default=0)

    department: Mapped[Department | None] = relationship(back_populates="projects")
    manager: Mapped[Employee | None] = relationship(back_populates="managed_projects", foreign_keys=[manager_id])
    assignments: Mapped[list["EmployeeProject"]] = relationship(
        back_populates="project",
        cascade="all, delete-orphan",
    )


class EmployeeProject(Base):
    __tablename__ = "employee_projects"

    id: Mapped[int] = mapped_column(primary_key=True)
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.id", ondelete="CASCADE"), nullable=False)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    allocation_percent: Mapped[int] = mapped_column(nullable=False, default=50)
    role: Mapped[str | None] = mapped_column(String(120), nullable=True)

    employee: Mapped[Employee] = relationship(back_populates="project_assignments")
    project: Mapped[Project] = relationship(back_populates="assignments")
