from contextlib import contextmanager

from psycopg import connect
from psycopg.rows import dict_row

from app.core.config import settings
from app.core.security import hash_password

PG_CONN = None


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS departments (
    id SERIAL PRIMARY KEY,
    name VARCHAR(120) NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS employees (
    id SERIAL PRIMARY KEY,
    employee_number VARCHAR(40) NOT NULL UNIQUE,
    first_name VARCHAR(80) NOT NULL,
    last_name VARCHAR(80) NOT NULL,
    email VARCHAR(255) NOT NULL UNIQUE,
    title VARCHAR(120) NOT NULL,
    department_id INTEGER REFERENCES departments(id),
    manager_id INTEGER REFERENCES employees(id),
    career_level VARCHAR(80),
    hire_date DATE,
    status VARCHAR(30) NOT NULL DEFAULT 'active',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    employee_id INTEGER REFERENCES employees(id),
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    password_salt VARCHAR(120) NOT NULL,
    role VARCHAR(30) NOT NULL CHECK (role IN ('employee', 'manager', 'hr_admin')),
    is_active BOOLEAN NOT NULL DEFAULT true,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS competencies (
    id SERIAL PRIMARY KEY,
    name VARCHAR(120) NOT NULL UNIQUE,
    category VARCHAR(80) NOT NULL,
    description TEXT,
    target_level INTEGER NOT NULL CHECK (target_level BETWEEN 1 AND 5)
);

CREATE TABLE IF NOT EXISTS employee_competencies (
    id SERIAL PRIMARY KEY,
    employee_id INTEGER NOT NULL REFERENCES employees(id) ON DELETE CASCADE,
    competency_id INTEGER NOT NULL REFERENCES competencies(id) ON DELETE CASCADE,
    current_level INTEGER NOT NULL CHECK (current_level BETWEEN 1 AND 5),
    target_level INTEGER NOT NULL CHECK (target_level BETWEEN 1 AND 5),
    assessed_at DATE NOT NULL DEFAULT CURRENT_DATE,
    UNIQUE(employee_id, competency_id)
);

CREATE TABLE IF NOT EXISTS performance_reviews (
    id SERIAL PRIMARY KEY,
    employee_id INTEGER NOT NULL REFERENCES employees(id) ON DELETE CASCADE,
    reviewer_id INTEGER REFERENCES employees(id),
    review_period VARCHAR(80) NOT NULL,
    rating NUMERIC(3, 2) NOT NULL CHECK (rating BETWEEN 1 AND 5),
    strengths TEXT,
    improvement_areas TEXT,
    status VARCHAR(30) NOT NULL DEFAULT 'draft',
    reviewed_at DATE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS development_plans (
    id SERIAL PRIMARY KEY,
    employee_id INTEGER NOT NULL REFERENCES employees(id) ON DELETE CASCADE,
    title VARCHAR(160) NOT NULL,
    career_goal TEXT,
    status VARCHAR(30) NOT NULL DEFAULT 'active',
    start_date DATE NOT NULL DEFAULT CURRENT_DATE,
    target_date DATE,
    progress_percent INTEGER NOT NULL DEFAULT 0 CHECK (progress_percent BETWEEN 0 AND 100),
    completed_at DATE
);

CREATE TABLE IF NOT EXISTS development_goals (
    id SERIAL PRIMARY KEY,
    plan_id INTEGER NOT NULL REFERENCES development_plans(id) ON DELETE CASCADE,
    competency_id INTEGER REFERENCES competencies(id),
    description TEXT NOT NULL,
    success_measure TEXT,
    status VARCHAR(30) NOT NULL DEFAULT 'not_started',
    due_date DATE
);

CREATE TABLE IF NOT EXISTS training_courses (
    id SERIAL PRIMARY KEY,
    name VARCHAR(160) NOT NULL UNIQUE,
    provider VARCHAR(120),
    competency_id INTEGER REFERENCES competencies(id),
    hours NUMERIC(5, 2) DEFAULT 0
);

CREATE TABLE IF NOT EXISTS training_records (
    id SERIAL PRIMARY KEY,
    employee_id INTEGER NOT NULL REFERENCES employees(id) ON DELETE CASCADE,
    course_id INTEGER NOT NULL REFERENCES training_courses(id),
    status VARCHAR(30) NOT NULL DEFAULT 'planned',
    due_date DATE,
    completed_at DATE,
    score NUMERIC(5, 2),
    notes TEXT
);

CREATE TABLE IF NOT EXISTS projects (
    id SERIAL PRIMARY KEY,
    name VARCHAR(160) NOT NULL UNIQUE,
    department_id INTEGER REFERENCES departments(id),
    manager_id INTEGER REFERENCES employees(id),
    status VARCHAR(30) NOT NULL DEFAULT 'active',
    delivery_status VARCHAR(40) NOT NULL DEFAULT 'on_track',
    start_date DATE,
    end_date DATE,
    project_performance_score NUMERIC(5, 2) NOT NULL DEFAULT 0,
    completion_percentage INTEGER NOT NULL DEFAULT 0 CHECK (completion_percentage BETWEEN 0 AND 100),
    team_performance_score NUMERIC(5, 2) NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS employee_projects (
    id SERIAL PRIMARY KEY,
    employee_id INTEGER NOT NULL REFERENCES employees(id) ON DELETE CASCADE,
    project_id INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    allocation_percent INTEGER NOT NULL DEFAULT 50 CHECK (allocation_percent BETWEEN 1 AND 100),
    role VARCHAR(120),
    UNIQUE(employee_id, project_id)
);
"""


def schema_is_ready(cur) -> bool:
    cur.execute(
        """
        SELECT
            (
                SELECT count(*)
                FROM information_schema.tables
                WHERE table_schema = 'public'
                  AND table_name IN (
                    'departments',
                    'employees',
                    'users',
                    'competencies',
                    'employee_competencies',
                    'performance_reviews',
                    'development_plans',
                    'development_goals',
                    'training_courses',
                    'training_records',
                    'projects',
                    'employee_projects'
                  )
            ) = 12
            AND (
                SELECT count(*)
                FROM information_schema.columns
                WHERE table_schema = 'public'
                  AND (
                    (table_name = 'development_plans' AND column_name IN ('progress_percent', 'completed_at'))
                    OR (table_name = 'training_records' AND column_name = 'due_date')
                    OR (table_name = 'projects' AND column_name IN ('delivery_status', 'team_performance_score'))
                  )
            ) = 5 AS ready;
        """
    )
    return bool(cur.fetchone()["ready"])


def get_connection():
    global PG_CONN
    if PG_CONN is None or PG_CONN.closed:
        PG_CONN = connect(settings.postgres_config, row_factory=dict_row)
    return PG_CONN


@contextmanager
def cursor():
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            yield cur
        conn.commit()
    except Exception:
        conn.rollback()
        raise


def init_schema():
    with cursor() as cur:
        if schema_is_ready(cur):
            return
        # Lambda can run dashboard requests concurrently; serialize DDL/seed work
        # so startup initialization does not deadlock with read queries.
        cur.execute("SELECT pg_advisory_xact_lock(197724633);")
        if schema_is_ready(cur):
            return
        cur.execute(SCHEMA_SQL)
        cur.execute("ALTER TABLE development_plans ADD COLUMN IF NOT EXISTS progress_percent INTEGER NOT NULL DEFAULT 0;")
        cur.execute("ALTER TABLE development_plans ADD COLUMN IF NOT EXISTS completed_at DATE;")
        cur.execute("ALTER TABLE training_records ADD COLUMN IF NOT EXISTS due_date DATE;")
        cur.execute("ALTER TABLE projects ADD COLUMN IF NOT EXISTS delivery_status VARCHAR(40) NOT NULL DEFAULT 'on_track';")
        cur.execute("ALTER TABLE projects ADD COLUMN IF NOT EXISTS team_performance_score NUMERIC(5, 2) NOT NULL DEFAULT 0;")
        cur.execute(
            """
            INSERT INTO departments (name)
            VALUES ('Engineering'), ('HR'), ('Finance'), ('Product'), ('Operations'), ('QA'), ('DevOps'), ('People Operations')
            ON CONFLICT DO NOTHING;
            """
        )
        cur.execute(
            """
            INSERT INTO employees (employee_number, first_name, last_name, email, title, department_id, career_level)
            SELECT 'E-1001', 'Asha', 'Raman', 'asha.raman@acme.test', 'Engineering Manager', d.id, 'M3'
            FROM departments d WHERE d.name = 'Engineering'
            ON CONFLICT DO NOTHING;
            """
        )
        cur.execute(
            """
            INSERT INTO employees (employee_number, first_name, last_name, email, title, department_id, career_level)
            SELECT 'E-1002', 'Swasti', 'Arya', 'swasti.arya@acme.test', 'HR Business Partner', d.id, 'P4'
            FROM departments d WHERE d.name = 'HR'
            ON CONFLICT DO NOTHING;
            """
        )
        cur.execute(
            """
            UPDATE employees
            SET first_name = 'Swasti',
                last_name = 'Arya',
                email = 'swasti.arya@acme.test',
                title = 'HR Business Partner',
                department_id = (SELECT id FROM departments WHERE name = 'HR'),
                career_level = 'P4'
            WHERE employee_number = 'E-1002';
            """
        )
        cur.execute(
            """
            INSERT INTO employees (employee_number, first_name, last_name, email, title, department_id, career_level)
            SELECT 'E-1003', 'Rahul', 'Sharma', 'rahul.sharma@acme.test', 'Software Engineer', d.id, 'L2'
            FROM departments d WHERE d.name = 'Engineering'
            ON CONFLICT DO NOTHING;
            """
        )
        seed_user(cur, "asha.raman@acme.test", "manager", "manager123")
        sync_hr_admin_user(cur)
        seed_user(cur, "rahul.sharma@acme.test", "employee", "employee123")
        cur.execute(
            """
            INSERT INTO competencies (name, category, description, target_level)
            VALUES
                ('Technical Delivery', 'Execution', 'Delivers reliable business outcomes through technical work.', 4),
                ('Coaching', 'Leadership', 'Helps employees grow through feedback and support.', 4),
                ('Stakeholder Communication', 'Collaboration', 'Communicates progress, risks, and decisions clearly.', 4)
            ON CONFLICT DO NOTHING;
            """
        )
        cur.execute(
            """
            INSERT INTO training_courses (name, provider, hours)
            VALUES
                ('Performance Feedback Essentials', 'ACME Learning', 3),
                ('Advanced Technical Delivery', 'ACME Learning', 6),
                ('Career Growth Planning', 'ACME Learning', 2)
            ON CONFLICT DO NOTHING;
            """
        )
        seed_enterprise_demo_data(cur)
        seed_project_demo_data(cur)


def seed_user(cur, email: str, role: str, password: str):
    salt = f"{email}:workshop"
    cur.execute(
        """
        INSERT INTO users (employee_id, email, password_hash, password_salt, role)
        SELECT e.id, e.email, %s, %s, %s
        FROM employees e
        WHERE e.email = %s
        ON CONFLICT DO NOTHING;
        """,
        (hash_password(password, salt), salt, role, email),
    )


def sync_hr_admin_user(cur):
    email = "swasti.arya@acme.test"
    salt = f"{email}:workshop"
    password_hash = hash_password("admin123", salt)
    cur.execute(
        """
        UPDATE users u
        SET email = %s,
            password_hash = %s,
            password_salt = %s,
            role = 'hr_admin',
            is_active = true
        FROM employees e
        WHERE e.employee_number = 'E-1002'
          AND u.employee_id = e.id;
        """,
        (email, password_hash, salt),
    )
    cur.execute(
        """
        INSERT INTO users (employee_id, email, password_hash, password_salt, role, is_active)
        SELECT e.id, e.email, %s, %s, 'hr_admin', true
        FROM employees e
        WHERE e.employee_number = 'E-1002'
          AND NOT EXISTS (
              SELECT 1 FROM users u
              WHERE u.email = %s OR u.employee_id = e.id
          );
        """,
        (password_hash, salt, email),
    )


def seed_enterprise_demo_data(cur):
    employees = [
        ("E-1004", "Vikram", "Mehta", "vikram.mehta@acme.test", "Senior Product Manager", "Product", "P5", "2020-08-17", None),
        ("E-1005", "Neha", "Kapoor", "neha.kapoor@acme.test", "Finance Controller", "Finance", "M2", "2019-11-04", None),
        ("E-1006", "Arjun", "Nair", "arjun.nair@acme.test", "Operations Lead", "Operations", "M2", "2021-02-08", None),
        ("E-1007", "Priya", "Iyer", "priya.iyer@acme.test", "QA Manager", "QA", "M2", "2020-06-22", None),
        ("E-1008", "Rohan", "Kulkarni", "rohan.kulkarni@acme.test", "DevOps Manager", "DevOps", "M2", "2018-12-10", None),
        ("E-1009", "Meera", "Joshi", "meera.joshi@acme.test", "Senior Frontend Engineer", "Engineering", "L4", "2021-07-12", "E-1001"),
        ("E-1010", "Karan", "Malhotra", "karan.malhotra@acme.test", "Backend Engineer", "Engineering", "L3", "2022-01-18", "E-1001"),
        ("E-1011", "Ananya", "Rao", "ananya.rao@acme.test", "Full Stack Engineer", "Engineering", "L3", "2022-05-09", "E-1001"),
        ("E-1012", "Siddharth", "Menon", "siddharth.menon@acme.test", "Staff Engineer", "Engineering", "L5", "2018-04-16", "E-1001"),
        ("E-1013", "Ishita", "Banerjee", "ishita.banerjee@acme.test", "Data Engineer", "Engineering", "L3", "2021-10-25", "E-1001"),
        ("E-1014", "Nikhil", "Verma", "nikhil.verma@acme.test", "Frontend Engineer", "Engineering", "L2", "2023-03-13", "E-1001"),
        ("E-1015", "Pooja", "Saxena", "pooja.saxena@acme.test", "HR Generalist", "HR", "P3", "2022-04-04", "E-1002"),
        ("E-1016", "Dev", "Patel", "dev.patel@acme.test", "Talent Acquisition Specialist", "HR", "P2", "2023-01-09", "E-1002"),
        ("E-1017", "Sneha", "Reddy", "sneha.reddy@acme.test", "Payroll Analyst", "Finance", "P3", "2021-09-06", "E-1005"),
        ("E-1018", "Amit", "Agarwal", "amit.agarwal@acme.test", "Financial Analyst", "Finance", "P2", "2023-06-19", "E-1005"),
        ("E-1019", "Tanya", "Sinha", "tanya.sinha@acme.test", "Product Analyst", "Product", "P3", "2022-02-14", "E-1004"),
        ("E-1020", "Harsh", "Gupta", "harsh.gupta@acme.test", "Associate Product Manager", "Product", "P2", "2023-08-07", "E-1004"),
        ("E-1021", "Lakshmi", "Pillai", "lakshmi.pillai@acme.test", "Operations Analyst", "Operations", "P3", "2021-12-01", "E-1006"),
        ("E-1022", "Kabir", "Khan", "kabir.khan@acme.test", "Process Improvement Specialist", "Operations", "P3", "2022-09-12", "E-1006"),
        ("E-1023", "Maya", "Desai", "maya.desai@acme.test", "QA Engineer", "QA", "L2", "2023-02-20", "E-1007"),
        ("E-1024", "Aditya", "Bose", "aditya.bose@acme.test", "Senior QA Automation Engineer", "QA", "L4", "2020-10-05", "E-1007"),
        ("E-1025", "Fatima", "Sheikh", "fatima.sheikh@acme.test", "Site Reliability Engineer", "DevOps", "L4", "2021-05-17", "E-1008"),
        ("E-1026", "Manav", "Chopra", "manav.chopra@acme.test", "Cloud Engineer", "DevOps", "L3", "2022-11-21", "E-1008"),
        ("E-1027", "Divya", "Krishnan", "divya.krishnan@acme.test", "Security Engineer", "DevOps", "L3", "2021-03-29", "E-1008"),
        ("E-1028", "Saurabh", "Mishra", "saurabh.mishra@acme.test", "Software Engineer", "Engineering", "L2", "2023-09-11", "E-1001"),
        ("E-1029", "Ritika", "Shah", "ritika.shah@acme.test", "Engineering Lead", "Engineering", "M1", "2019-07-15", "E-1001"),
        ("E-1030", "Omkar", "Bhat", "omkar.bhat@acme.test", "Database Engineer", "Engineering", "L3", "2020-02-24", "E-1001"),
        ("E-1031", "Janvi", "Trivedi", "janvi.trivedi@acme.test", "Business Operations Manager", "Operations", "M1", "2020-09-28", "E-1006"),
        ("E-1032", "Yash", "Mathur", "yash.mathur@acme.test", "People Analytics Specialist", "HR", "P3", "2022-06-27", "E-1002"),
    ]
    for employee in employees:
        cur.execute(
            """
            INSERT INTO employees (employee_number, first_name, last_name, email, title, department_id, career_level, hire_date)
            SELECT %s, %s, %s, %s, %s, d.id, %s, %s
            FROM departments d WHERE d.name = %s
            ON CONFLICT (employee_number) DO UPDATE
            SET first_name = EXCLUDED.first_name,
                last_name = EXCLUDED.last_name,
                email = EXCLUDED.email,
                title = EXCLUDED.title,
                department_id = EXCLUDED.department_id,
                career_level = EXCLUDED.career_level,
                hire_date = EXCLUDED.hire_date;
            """,
            (employee[0], employee[1], employee[2], employee[3], employee[4], employee[6], employee[7], employee[5]),
        )
    for employee_number, *_rest, manager_number in employees:
        if manager_number:
            cur.execute(
                """
                UPDATE employees e
                SET manager_id = m.id
                FROM employees m
                WHERE e.employee_number = %s AND m.employee_number = %s;
                """,
                (employee_number, manager_number),
            )

    competencies = [
        ("React", "Engineering", "Builds maintainable enterprise frontend experiences.", 4),
        ("Python", "Engineering", "Writes reliable services, automation, and data workflows.", 4),
        ("SQL", "Data", "Models, queries, and analyzes relational data effectively.", 4),
        ("AWS", "Cloud", "Operates workloads on AWS with cost and reliability awareness.", 4),
        ("Leadership", "Leadership", "Sets direction, coaches teams, and removes blockers.", 4),
        ("Communication", "Collaboration", "Communicates decisions, tradeoffs, and progress clearly.", 4),
        ("FastAPI", "Engineering", "Builds secure and observable APIs with FastAPI.", 4),
        ("PostgreSQL", "Data", "Designs and tunes PostgreSQL-backed systems.", 4),
        ("DevOps", "Cloud", "Improves CI/CD, deployment, monitoring, and incident response.", 4),
        ("Quality Automation", "Quality", "Creates automated regression and integration coverage.", 4),
        ("Product Strategy", "Product", "Connects customer needs, metrics, and roadmap decisions.", 4),
        ("Financial Analysis", "Finance", "Builds forecasts, controls, and business performance insight.", 4),
    ]
    for competency in competencies:
        cur.execute(
            """
            INSERT INTO competencies (name, category, description, target_level)
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (name) DO UPDATE
            SET category = EXCLUDED.category,
                description = EXCLUDED.description,
                target_level = EXCLUDED.target_level;
            """,
            competency,
        )

    courses = [
        ("React Enterprise Patterns", "ACME Learning", "React", 5),
        ("Python Service Reliability", "ACME Learning", "Python", 6),
        ("Advanced SQL for Analytics", "DataCamp Enterprise", "SQL", 4),
        ("AWS Well-Architected Practitioner", "AWS Skill Builder", "AWS", 8),
        ("FastAPI Production APIs", "ACME Learning", "FastAPI", 5),
        ("PostgreSQL Performance Tuning", "ACME Learning", "PostgreSQL", 5),
        ("DevOps Incident Readiness", "CloudOps Academy", "DevOps", 4),
        ("Leadership for New Managers", "ACME Leadership Lab", "Leadership", 6),
        ("Executive Communication", "ACME Leadership Lab", "Communication", 3),
        ("QA Automation with Playwright", "ACME Learning", "Quality Automation", 5),
    ]
    for course in courses:
        cur.execute(
            """
            INSERT INTO training_courses (name, provider, competency_id, hours)
            SELECT %s, %s, c.id, %s FROM competencies c WHERE c.name = %s
            ON CONFLICT (name) DO UPDATE
            SET provider = EXCLUDED.provider,
                competency_id = EXCLUDED.competency_id,
                hours = EXCLUDED.hours;
            """,
            (course[0], course[1], course[3], course[2]),
        )

    skill_names = [item[0] for item in competencies]
    employee_numbers = ["E-1001", "E-1002", "E-1003"] + [item[0] for item in employees]
    for index, employee_number in enumerate(employee_numbers):
        selected = [skill_names[(index + offset) % len(skill_names)] for offset in range(5)]
        for offset, skill_name in enumerate(selected):
            current_level = ((index + offset) % 4) + 1
            target_level = min(4, current_level + (1 if (index + offset) % 3 else 0))
            cur.execute(
                """
                INSERT INTO employee_competencies (employee_id, competency_id, current_level, target_level, assessed_at)
                SELECT e.id, c.id, %s, %s, %s
                FROM employees e, competencies c
                WHERE e.employee_number = %s AND c.name = %s
                ON CONFLICT (employee_id, competency_id) DO UPDATE
                SET current_level = EXCLUDED.current_level,
                    target_level = EXCLUDED.target_level,
                    assessed_at = EXCLUDED.assessed_at;
                """,
                (current_level, target_level, "2026-04-15", employee_number, skill_name),
            )

    periods = [("2025 Q3", "2025-10-15"), ("2025 Q4", "2026-01-15"), ("2026 Q1", "2026-04-15")]
    strengths = [
        "Consistently delivers reliable outcomes and supports cross-functional partners.",
        "Shows strong ownership, clear execution, and thoughtful stakeholder updates.",
        "Raises delivery quality through careful analysis and practical improvements.",
        "Builds trust across teams and follows through on committed priorities.",
    ]
    improvements = [
        "Continue improving prioritization when multiple urgent requests arrive together.",
        "Increase documentation depth for smoother handoffs and operational continuity.",
        "Take more visible ownership of mentoring and knowledge sharing.",
        "Strengthen early risk communication on ambiguous initiatives.",
    ]
    for index, employee_number in enumerate(employee_numbers):
        reviewer_number = "E-1001" if employee_number not in {"E-1001", "E-1002"} else "E-1002"
        for period_index, (period, reviewed_at) in enumerate(periods):
            rating = 2 + ((index + period_index) % 4)
            if index % 7 == 0:
                rating = 5
            elif index % 6 == 0:
                rating = 3
            cur.execute(
                """
                INSERT INTO performance_reviews (
                    employee_id, reviewer_id, review_period, rating, strengths, improvement_areas, status, reviewed_at
                )
                SELECT e.id, r.id, %s, %s, %s, %s, 'completed', %s
                FROM employees e
                LEFT JOIN employees r ON r.employee_number = %s
                WHERE e.employee_number = %s
                  AND NOT EXISTS (
                      SELECT 1 FROM performance_reviews pr
                      WHERE pr.employee_id = e.id AND pr.review_period = %s
                  );
                """,
                (
                    period,
                    rating,
                    strengths[(index + period_index) % len(strengths)],
                    improvements[(index + period_index) % len(improvements)],
                    reviewed_at,
                    reviewer_number,
                    employee_number,
                    period,
                ),
            )

    plan_statuses = [
        ("completed", 100, "2025-11-01", "2026-01-31", "2026-01-26"),
        ("active", 65, "2026-02-01", "2026-05-13", None),
        ("active", 35, "2026-01-15", "2026-04-30", None),
        ("paused", 45, "2026-02-15", "2026-05-10", None),
    ]
    for index, employee_number in enumerate(employee_numbers):
        status, progress, start_date, target_date, completed_at = plan_statuses[index % len(plan_statuses)]
        cur.execute(
            """
            INSERT INTO development_plans (
                employee_id, title, career_goal, status, start_date, target_date, progress_percent, completed_at
            )
            SELECT e.id, %s, %s, %s, %s, %s, %s, %s
            FROM employees e
            WHERE e.employee_number = %s
              AND NOT EXISTS (
                  SELECT 1 FROM development_plans dp
                  WHERE dp.employee_id = e.id AND dp.title = %s
              );
            """,
            (
                "FY26 Growth Plan",
                "Build stronger impact in current role and prepare for the next career level.",
                status,
                start_date,
                target_date,
                progress,
                completed_at,
                employee_number,
                "FY26 Growth Plan",
            ),
        )

    course_names = [item[0] for item in courses]
    for index, employee_number in enumerate(employee_numbers):
        for offset in range(3):
            course_name = course_names[(index + offset) % len(course_names)]
            status = ["completed", "in_progress", "planned"][(index + offset) % 3]
            due_date = ["2026-03-31", "2026-05-10", "2026-05-13"][(index + offset) % 3]
            completed_at = "2026-04-20" if status == "completed" else None
            score = 78 + ((index + offset) % 20) if status == "completed" else None
            cur.execute(
                """
                INSERT INTO training_records (employee_id, course_id, status, due_date, completed_at, score, notes)
                SELECT e.id, tc.id, %s, %s, %s, %s, %s
                FROM employees e, training_courses tc
                WHERE e.employee_number = %s AND tc.name = %s
                  AND NOT EXISTS (
                      SELECT 1 FROM training_records tr
                      WHERE tr.employee_id = e.id AND tr.course_id = tc.id
                  );
                """,
                (
                    status,
                    due_date,
                    completed_at,
                    score,
                    "Seeded enterprise demo training record",
                    employee_number,
                    course_name,
                ),
            )


def seed_project_demo_data(cur):
    projects = [
        ("Customer 360 Platform", "Engineering", "E-1001", "active", "on_track", "2026-01-08", "2026-05-13", 88, 82, 86),
        ("Payroll Automation", "Finance", "E-1005", "completed", "delivered", "2025-10-01", "2026-02-28", 91, 100, 89),
        ("Mobile App Quality Sprint", "QA", "E-1007", "active", "at_risk", "2026-02-03", "2026-05-10", 72, 68, 74),
        ("Cloud Cost Optimization", "DevOps", "E-1008", "active", "on_track", "2026-01-20", "2026-05-13", 84, 76, 82),
        ("People Analytics Rollout", "HR", "E-1002", "completed", "delivered", "2025-11-15", "2026-03-31", 86, 100, 85),
        ("Product Usage Insights", "Product", "E-1004", "active", "on_track", "2026-02-10", "2026-05-13", 79, 71, 80),
        ("Vendor Operations Hub", "Operations", "E-1006", "active", "delayed", "2026-01-12", "2026-04-30", 63, 54, 66),
        ("Database Reliability Upgrade", "Engineering", "E-1029", "completed", "delivered", "2025-09-01", "2026-01-31", 93, 100, 91),
    ]
    for project in projects:
        cur.execute(
            """
            INSERT INTO projects (
                name, department_id, manager_id, status, delivery_status, start_date, end_date,
                project_performance_score, completion_percentage, team_performance_score
            )
            SELECT %s, d.id, m.id, %s, %s, %s, %s, %s, %s, %s
            FROM departments d
            LEFT JOIN employees m ON m.employee_number = %s
            WHERE d.name = %s
            ON CONFLICT (name) DO UPDATE
            SET department_id = EXCLUDED.department_id,
                manager_id = EXCLUDED.manager_id,
                status = EXCLUDED.status,
                delivery_status = EXCLUDED.delivery_status,
                start_date = EXCLUDED.start_date,
                end_date = EXCLUDED.end_date,
                project_performance_score = EXCLUDED.project_performance_score,
                completion_percentage = EXCLUDED.completion_percentage,
                team_performance_score = EXCLUDED.team_performance_score;
            """,
            (project[0], project[3], project[4], project[5], project[6], project[7], project[8], project[9], project[2], project[1]),
        )

    assignments = {
        "Customer 360 Platform": [("E-1009", 80, "Frontend Lead"), ("E-1010", 70, "API Engineer"), ("E-1011", 60, "Full Stack Engineer"), ("E-1012", 50, "Architecture Advisor"), ("E-1030", 40, "Database Engineer")],
        "Payroll Automation": [("E-1017", 80, "Payroll SME"), ("E-1018", 60, "Finance Analyst"), ("E-1015", 40, "HR Partner")],
        "Mobile App Quality Sprint": [("E-1023", 80, "QA Engineer"), ("E-1024", 70, "Automation Lead"), ("E-1014", 50, "Frontend Engineer")],
        "Cloud Cost Optimization": [("E-1025", 80, "SRE"), ("E-1026", 70, "Cloud Engineer"), ("E-1027", 50, "Security Engineer")],
        "People Analytics Rollout": [("E-1032", 80, "People Analyst"), ("E-1015", 50, "HR Generalist"), ("E-1013", 40, "Data Engineer")],
        "Product Usage Insights": [("E-1019", 80, "Product Analyst"), ("E-1020", 60, "Associate PM"), ("E-1013", 50, "Data Engineer")],
        "Vendor Operations Hub": [("E-1021", 80, "Operations Analyst"), ("E-1022", 70, "Process Specialist"), ("E-1031", 60, "Operations Manager")],
        "Database Reliability Upgrade": [("E-1030", 80, "Database Engineer"), ("E-1012", 60, "Staff Engineer"), ("E-1025", 40, "SRE")],
    }
    for project_name, members in assignments.items():
        for employee_number, allocation, role in members:
            cur.execute(
                """
                INSERT INTO employee_projects (employee_id, project_id, allocation_percent, role)
                SELECT e.id, p.id, %s, %s
                FROM employees e, projects p
                WHERE e.employee_number = %s AND p.name = %s
                ON CONFLICT (employee_id, project_id) DO UPDATE
                SET allocation_percent = EXCLUDED.allocation_percent,
                    role = EXCLUDED.role;
                """,
                (allocation, role, employee_number, project_name),
            )


def database_summary() -> dict:
    init_schema()
    with cursor() as cur:
        cur.execute(
            """
            SELECT
                (SELECT count(*) FROM employees) AS employees,
                (SELECT count(*) FROM competencies) AS competencies,
                (SELECT count(*) FROM performance_reviews) AS reviews,
                (SELECT count(*) FROM development_plans) AS development_plans,
                (SELECT count(*) FROM training_records) AS training_records,
                (SELECT count(*) FROM projects) AS projects;
            """
        )
        return cur.fetchone()
