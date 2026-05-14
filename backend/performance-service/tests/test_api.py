import os
import sys
import unittest
import asyncio
import json
from pathlib import Path

import psycopg


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

TEST_DB = f"performance_service_test_{os.getpid()}"
PG_ADMIN = {
    "host": os.getenv("POSTGRES_HOST", "/tmp"),
    "port": os.getenv("POSTGRES_PORT", "55432"),
    "user": os.getenv("POSTGRES_USER", "postgres"),
    "password": os.getenv("POSTGRES_PASS", "postgres123"),
    "dbname": "postgres",
}

os.environ.setdefault("POSTGRES_HOST", PG_ADMIN["host"])
os.environ.setdefault("POSTGRES_PORT", PG_ADMIN["port"])
os.environ.setdefault("POSTGRES_USER", PG_ADMIN["user"])
os.environ.setdefault("POSTGRES_PASS", PG_ADMIN["password"])
os.environ["POSTGRES_NAME"] = TEST_DB


def admin_conn(dbname="postgres"):
    return psycopg.connect(
        host=PG_ADMIN["host"],
        port=PG_ADMIN["port"],
        user=PG_ADMIN["user"],
        password=PG_ADMIN["password"],
        dbname=dbname,
        autocommit=True,
    )


try:
    with admin_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(f'DROP DATABASE IF EXISTS "{TEST_DB}" WITH (FORCE)')
            cur.execute(f'CREATE DATABASE "{TEST_DB}"')
    POSTGRES_AVAILABLE = True
except Exception as exc:  # pragma: no cover - exercised only when local Postgres is absent
    POSTGRES_AVAILABLE = False
    POSTGRES_ERROR = exc


if POSTGRES_AVAILABLE:
    from app.main import app
    from app import database as app_database
    from app import db as app_db


class TestResponse:
    def __init__(self, status_code, headers, body):
        self.status_code = status_code
        self.headers = headers
        self.content = body
        self.text = body.decode("utf-8")

    def json(self):
        return json.loads(self.text) if self.text else None


class ASGITestClient:
    def __init__(self, app):
        self.app = app

    def close(self):
        return None

    def get(self, path, headers=None):
        return self.request("GET", path, headers=headers)

    def post(self, path, json=None, headers=None):
        return self.request("POST", path, json_body=json, headers=headers)

    def put(self, path, json=None, headers=None):
        return self.request("PUT", path, json_body=json, headers=headers)

    def delete(self, path, headers=None):
        return self.request("DELETE", path, headers=headers)

    def request(self, method, path, json_body=None, headers=None):
        return asyncio.run(self._request(method, path, json_body=json_body, headers=headers or {}))

    async def _request(self, method, path, json_body=None, headers=None):
        body = b""
        request_headers = [(b"host", b"testserver")]
        if json_body is not None:
            body = json.dumps(json_body).encode("utf-8")
            request_headers.append((b"content-type", b"application/json"))
        for key, value in (headers or {}).items():
            request_headers.append((key.lower().encode("latin-1"), value.encode("latin-1")))

        if "?" in path:
            raw_path, query_string = path.split("?", 1)
        else:
            raw_path, query_string = path, ""

        scope = {
            "type": "http",
            "asgi": {"version": "3.0"},
            "http_version": "1.1",
            "method": method,
            "scheme": "http",
            "path": raw_path,
            "raw_path": raw_path.encode("ascii"),
            "query_string": query_string.encode("ascii"),
            "headers": request_headers,
            "client": ("testclient", 50000),
            "server": ("testserver", 80),
        }
        messages = []
        request_sent = False

        async def receive():
            nonlocal request_sent
            if not request_sent:
                request_sent = True
                return {"type": "http.request", "body": body, "more_body": False}
            return {"type": "http.disconnect"}

        async def send(message):
            messages.append(message)

        await self.app(scope, receive, send)

        status_code = 500
        response_headers = {}
        chunks = []
        for message in messages:
            if message["type"] == "http.response.start":
                status_code = message["status"]
                response_headers = {key.decode("latin-1"): value.decode("latin-1") for key, value in message.get("headers", [])}
            elif message["type"] == "http.response.body":
                chunks.append(message.get("body", b""))

        return TestResponse(status_code, response_headers, b"".join(chunks))


@unittest.skipUnless(POSTGRES_AVAILABLE, f"Postgres unavailable: {globals().get('POSTGRES_ERROR')}")
class PerformanceServiceApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = ASGITestClient(app)
        cls.admin_session = cls.login("swasti.arya@acme.test", "admin123")
        cls.manager_session = cls.login("asha.raman@acme.test", "manager123")
        cls.employee_session = cls.login("rahul.sharma@acme.test", "employee123")
        cls.admin_headers = cls.auth_headers(cls.admin_session)
        cls.manager_headers = cls.auth_headers(cls.manager_session)
        cls.employee_headers = cls.auth_headers(cls.employee_session)

    @classmethod
    def tearDownClass(cls):
        cls.client.close()
        app_database.engine.dispose()
        if app_db.PG_CONN is not None:
            app_db.PG_CONN.close()
            app_db.PG_CONN = None
        with admin_conn() as conn:
            with conn.cursor() as cur:
                cur.execute(f'DROP DATABASE IF EXISTS "{TEST_DB}" WITH (FORCE)')

    @classmethod
    def login(cls, email, password):
        response = cls.client.post("/auth/login", json={"email": email, "password": password})
        assert response.status_code == 200, response.text
        return response.json()

    @staticmethod
    def auth_headers(session):
        return {"Authorization": f"Bearer {session['access_token']}"}

    def create_employee(self, suffix):
        payload = {
            "employee_number": f"T-{suffix}",
            "first_name": "Test",
            "last_name": suffix,
            "email": f"test.{suffix.lower()}@example.com",
            "title": "Test Engineer",
            "career_level": "L2",
            "status": "active",
        }
        response = self.client.post("/employees", json=payload, headers=self.admin_headers)
        self.assertEqual(response.status_code, 201, response.text)
        return response.json()

    def first_training_course_id(self):
        with admin_conn(TEST_DB) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT id FROM training_courses ORDER BY id LIMIT 1")
                return cur.fetchone()[0]

    def test_authentication_and_jwt_protected_routes(self):
        bad_login = self.client.post("/auth/login", json={"email": "swasti.arya@acme.test", "password": "wrong"})
        self.assertEqual(bad_login.status_code, 401)

        protected_without_token = self.client.get("/catalog/summary")
        self.assertEqual(protected_without_token.status_code, 401)

        protected_with_token = self.client.get("/catalog/summary", headers=self.admin_headers)
        self.assertEqual(protected_with_token.status_code, 200)
        self.assertEqual(protected_with_token.json()["requested_by"]["role"], "hr_admin")

        tampered_token = self.admin_session["access_token"][:-1] + "x"
        invalid_token = self.client.get("/catalog/summary", headers={"Authorization": f"Bearer {tampered_token}"})
        self.assertEqual(invalid_token.status_code, 401)

    def test_employee_crud_and_role_guards(self):
        forbidden_list = self.client.get("/employees", headers=self.employee_headers)
        self.assertEqual(forbidden_list.status_code, 403)

        invalid_employee = self.client.post(
            "/employees",
            json={"employee_number": "BAD", "first_name": "Bad", "last_name": "Email", "email": "bad", "title": "Tester"},
            headers=self.admin_headers,
        )
        self.assertEqual(invalid_employee.status_code, 422)

        employee = self.create_employee("EmployeeCrud")
        fetched = self.client.get(f"/employees/{employee['id']}", headers=self.admin_headers)
        self.assertEqual(fetched.status_code, 200)
        self.assertEqual(fetched.json()["email"], "test.employeecrud@example.com")

        listed = self.client.get("/employees?search=employeecrud", headers=self.admin_headers)
        self.assertEqual(listed.status_code, 200)
        self.assertEqual(listed.json()["total"], 1)

        updated = self.client.put(
            f"/employees/{employee['id']}",
            json={"title": "Senior Test Engineer"},
            headers=self.admin_headers,
        )
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.json()["title"], "Senior Test Engineer")

        deleted = self.client.delete(f"/employees/{employee['id']}", headers=self.admin_headers)
        self.assertEqual(deleted.status_code, 204)

    def test_performance_review_apis(self):
        employee = self.create_employee("ReviewSubject")
        invalid_final = self.client.post(
            "/performance-reviews",
            json={
                "employee_id": employee["id"],
                "reviewer_id": self.admin_session["user"]["employee_id"],
                "review_period": "2026 Q2",
                "rating": 4.2,
                "status": "final",
            },
            headers=self.admin_headers,
        )
        self.assertEqual(invalid_final.status_code, 400)

        created = self.client.post(
            "/performance-reviews",
            json={
                "employee_id": employee["id"],
                "reviewer_id": self.admin_session["user"]["employee_id"],
                "review_period": "2026 Q2",
                "rating": 4.2,
                "strengths": "Reliable delivery",
                "status": "draft",
            },
            headers=self.admin_headers,
        )
        self.assertEqual(created.status_code, 201, created.text)
        review = created.json()

        listed = self.client.get(f"/performance-reviews?employee_id={employee['id']}", headers=self.admin_headers)
        self.assertEqual(listed.status_code, 200)
        self.assertEqual(listed.json()["total"], 1)

        updated = self.client.put(f"/performance-reviews/{review['id']}", json={"rating": 4.5}, headers=self.admin_headers)
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.json()["rating"], 4.5)

        deleted = self.client.delete(f"/performance-reviews/{review['id']}", headers=self.admin_headers)
        self.assertEqual(deleted.status_code, 204)
        self.client.delete(f"/employees/{employee['id']}", headers=self.admin_headers)

    def test_competency_and_employee_skill_apis(self):
        employee = self.create_employee("SkillSubject")
        forbidden_create = self.client.post(
            "/competencies",
            json={"name": "Forbidden Skill", "category": "Testing", "target_level": 3},
            headers=self.employee_headers,
        )
        self.assertEqual(forbidden_create.status_code, 403)

        created = self.client.post(
            "/competencies",
            json={"name": "Scenario Testing", "category": "Quality", "description": "Writes useful tests", "target_level": 4},
            headers=self.admin_headers,
        )
        self.assertEqual(created.status_code, 201, created.text)
        competency = created.json()

        listed = self.client.get("/competencies?search=scenario", headers=self.admin_headers)
        self.assertEqual(listed.status_code, 200)
        self.assertEqual(listed.json()["total"], 1)

        assigned = self.client.post(
            "/employee-skills",
            json={
                "employee_id": employee["id"],
                "competency_id": competency["id"],
                "current_level": 2,
                "target_level": 4,
                "assessed_at": "2026-05-01",
            },
            headers=self.admin_headers,
        )
        self.assertEqual(assigned.status_code, 201, assigned.text)
        skill = assigned.json()

        duplicate = self.client.post(
            "/employee-skills",
            json={
                "employee_id": employee["id"],
                "competency_id": competency["id"],
                "current_level": 2,
                "target_level": 4,
            },
            headers=self.admin_headers,
        )
        self.assertEqual(duplicate.status_code, 409)

        updated = self.client.put(f"/employee-skills/{skill['id']}", json={"current_level": 3}, headers=self.admin_headers)
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.json()["current_level"], 3)

        self.assertEqual(self.client.delete(f"/employee-skills/{skill['id']}", headers=self.admin_headers).status_code, 204)
        self.assertEqual(self.client.delete(f"/competencies/{competency['id']}", headers=self.admin_headers).status_code, 204)
        self.client.delete(f"/employees/{employee['id']}", headers=self.admin_headers)

    def test_training_and_development_apis(self):
        employee = self.create_employee("LearningSubject")
        invalid_plan = self.client.post(
            "/development-plans",
            json={"employee_id": employee["id"], "title": "Finish without date", "status": "completed", "progress_percent": 100},
            headers=self.admin_headers,
        )
        self.assertEqual(invalid_plan.status_code, 400)

        plan_response = self.client.post(
            "/development-plans",
            json={
                "employee_id": employee["id"],
                "title": "Grow testing practice",
                "career_goal": "Broaden validation coverage",
                "status": "active",
                "target_date": "2026-08-01",
                "progress_percent": 25,
            },
            headers=self.admin_headers,
        )
        self.assertEqual(plan_response.status_code, 201, plan_response.text)
        plan = plan_response.json()

        plan_update = self.client.put(
            f"/development-plans/{plan['id']}",
            json={"status": "paused", "progress_percent": 25},
            headers=self.admin_headers,
        )
        self.assertEqual(plan_update.status_code, 200)
        self.assertEqual(plan_update.json()["status"], "paused")

        invalid_training = self.client.post(
            "/training-records",
            json={"employee_id": employee["id"], "course_id": self.first_training_course_id(), "status": "completed"},
            headers=self.admin_headers,
        )
        self.assertEqual(invalid_training.status_code, 400)

        training_response = self.client.post(
            "/training-records",
            json={
                "employee_id": employee["id"],
                "course_id": self.first_training_course_id(),
                "status": "planned",
                "due_date": "2026-09-01",
                "notes": "Assigned by test",
            },
            headers=self.admin_headers,
        )
        self.assertEqual(training_response.status_code, 201, training_response.text)
        training = training_response.json()

        training_update = self.client.put(
            f"/training-records/{training['id']}",
            json={"status": "in_progress"},
            headers=self.admin_headers,
        )
        self.assertEqual(training_update.status_code, 200)
        self.assertEqual(training_update.json()["status"], "in_progress")

        self.assertEqual(self.client.delete(f"/training-records/{training['id']}", headers=self.admin_headers).status_code, 204)
        self.assertEqual(self.client.delete(f"/development-plans/{plan['id']}", headers=self.admin_headers).status_code, 204)
        self.client.delete(f"/employees/{employee['id']}", headers=self.admin_headers)

    def test_analytics_attrition_project_and_team_endpoints(self):
        endpoints = [
            "/analytics/summary",
            "/analytics/high-performers?page_size=5",
            "/analytics/skill-gaps?page_size=5",
            "/analytics/promotion-readiness?page_size=5",
            "/analytics/training-completion",
            "/analytics/rating-distribution",
            "/analytics/skill-distribution",
            "/analytics/development-completion",
            "/analytics/growth-summary",
            "/analytics/project-outcomes?page_size=5",
            "/analytics/team-productivity?page_size=5",
        ]
        for endpoint in endpoints:
            response = self.client.get(endpoint, headers=self.admin_headers)
            self.assertEqual(response.status_code, 200, endpoint)
            self.assertIsInstance(response.json(), dict)

        first_attrition = self.client.get("/analytics/attrition-risk?page_size=50", headers=self.admin_headers)
        second_attrition = self.client.get("/analytics/attrition-risk?page_size=50", headers=self.admin_headers)
        self.assertEqual(first_attrition.status_code, 200)
        self.assertEqual(first_attrition.json(), second_attrition.json())
        self.assertIn("summary", first_attrition.json())
        self.assertIn("items", first_attrition.json())


if __name__ == "__main__":
    unittest.main()
