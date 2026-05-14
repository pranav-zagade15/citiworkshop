# Employee Performance Platform Plan

## Business Problem

ACME needs one place to manage employee performance, growth, skills, and training. Today that information is spread across email and spreadsheets, so managers and HR cannot easily see review history, skill gaps, development progress, or promotion readiness.

The platform should make performance and development data searchable, role-aware, and available to employees, managers, and HR from desktop or mobile.

## Core Entities

- `departments`: organizational grouping for employees.
- `employees`: people being reviewed and developed.
- `users`: login accounts connected to employees, with a role for RBAC.
- `competencies`: skill definitions such as Technical Delivery or Coaching.
- `employee_competencies`: current and target skill levels for each employee.
- `performance_reviews`: ratings, feedback, review periods, and review status.
- `development_plans`: career goals and active development plans.
- `development_goals`: measurable goals inside a plan, optionally tied to competencies.
- `training_courses`: available courses connected to competency growth.
- `training_records`: employee course completion and learning evidence.

## Relationships

- A department has many employees.
- An employee may have one manager, who is also an employee.
- A user account belongs to one employee.
- An employee has many performance reviews.
- An employee has many development plans.
- A development plan has many development goals.
- A competency can appear in many employee skill assessments.
- A competency can be supported by many training courses.
- An employee has many training records through courses.

## Backend Modules

- `core.config`: reads environment variables injected by the workshop Terraform/Lambda setup.
- `core.security`: hashes passwords and creates/verifies JWT access tokens.
- `db`: owns PostgreSQL connection reuse, schema creation, and seed data.
- `dependencies`: shared FastAPI authentication and role-check dependencies.
- `routers.health`: health and database readiness endpoints.
- `routers.auth`: login endpoint.
- `routers.catalog`: Phase 1 protected summary endpoints.

Future modules should add dedicated routers for employees, reviews, development plans, competencies, training, and reports.

## Frontend Pages And Components

- `LoginPage`: authenticates demo HR/manager users and stores the session.
- `DashboardPage`: shows backend/database status, entity counts, and searchable module cards.
- `AppLayout`: shared responsive shell with top navigation and sign out.
- `MetricTile`: reusable dashboard metric display.
- `services/api`: central API client for the workshop proxy path `/api/performance-service`.

Future pages should include employee directory, employee profile, review CRUD, development plan CRUD, competency matrix, training records, and skill gap report.

## PostgreSQL Schema

Phase 1 creates the foundational schema in PostgreSQL:

- `departments(id, name)`
- `employees(id, employee_number, first_name, last_name, email, title, department_id, manager_id, career_level, hire_date, status)`
- `users(id, employee_id, email, password_hash, password_salt, role, is_active)`
- `competencies(id, name, category, description, target_level)`
- `employee_competencies(id, employee_id, competency_id, current_level, target_level, assessed_at)`
- `performance_reviews(id, employee_id, reviewer_id, review_period, rating, strengths, improvement_areas, status, reviewed_at)`
- `development_plans(id, employee_id, title, career_goal, status, start_date, target_date)`
- `development_goals(id, plan_id, competency_id, description, success_measure, status, due_date)`
- `training_courses(id, name, provider, competency_id, hours)`
- `training_records(id, employee_id, course_id, status, completed_at, score, notes)`

The schema keeps transactional business data in PostgreSQL because reviews, plans, skill ratings, and training completions have clear relationships and need reliable filtering/reporting.

## Required APIs

Phase 1 implemented:

- `GET /`: service identity.
- `GET /health`: service and PostgreSQL schema readiness.
- `POST /auth/login`: returns a JWT and user profile.
- `GET /catalog/summary`: protected dashboard counts and module list.
- `POST /catalog/initialize`: HR-only schema initialization.

Future APIs:

- `GET/POST /employees`, `GET/PUT/DELETE /employees/{id}`
- `GET/POST /performance-reviews`, `GET/PUT/DELETE /performance-reviews/{id}`
- `GET/POST /development-plans`, `GET/PUT/DELETE /development-plans/{id}`
- `GET/POST /competencies`, `GET/PUT/DELETE /competencies/{id}`
- `GET/POST /training-records`, `GET/PUT/DELETE /training-records/{id}`
- `GET /reports/skill-gaps`
- `GET /reports/high-potential`

## Authentication And RBAC Flow

1. User submits email and password from React.
2. React calls `POST /api/performance-service/auth/login`.
3. FastAPI checks the PostgreSQL `users` table.
4. If valid, FastAPI returns a signed JWT with `sub`, `role`, and `employee_id`.
5. React stores the session in local storage for the workshop demo.
6. Protected API calls send `Authorization: Bearer <token>`.
7. FastAPI verifies the token and role before returning data.

Role intent:

- `employee`: can view own reviews, plans, competencies, and training.
- `manager`: can manage direct reports' reviews, goals, and skill assessments.
- `hr_admin`: can manage all platform data and reference catalogs.

## Implementation Order

1. Phase 1: foundation, schema, JWT login, dashboard shell.
2. Phase 2: employee directory and employee profile.
3. Phase 3: performance review CRUD and filters.
4. Phase 4: development plans and development goals.
5. Phase 5: competencies, employee skill assessments, skill gap report.
6. Phase 6: training catalog and training records.
7. Phase 7: polish RBAC, responsive flows, validation, tests, deployment checks.

## What To Build First

Build authentication, RBAC primitives, database schema, and a simple connected dashboard first. Every other requirement depends on these foundations: users need roles, business data needs relational tables, and the frontend needs a reliable API connection before CRUD screens are useful.

Phase 1 intentionally avoids advanced analytics or AI features. The goal is a small working vertical slice that proves the architecture and creates the base for workshop scoring.
