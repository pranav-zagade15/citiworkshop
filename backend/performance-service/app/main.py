from fastapi import FastAPI
from mangum import Mangum

from app.core.config import settings
from app.routers import analytics, auth, catalog, competencies, employees, health, performance_reviews, projects, training_development

app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="Employee performance and development management API.",
)

routers = (
    health.router,
    auth.router,
    catalog.router,
    employees.router,
    performance_reviews.router,
    projects.router,
    competencies.router,
    training_development.router,
    analytics.router,
)

for router in routers:
    app.include_router(router)
    app.include_router(router, prefix="/api/performance-service")

handler = Mangum(app)
