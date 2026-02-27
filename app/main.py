from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response

from app.config import settings
from app.database import client
from app.routes.cognitive import router as cognitive_router
from app.routes.dashboard import router as dashboard_router
from app.routes.quiz import router as quiz_router
from app.routes.scenario import router as scenario_router
from app.routes.session import router as session_router
from app.routes.survival import router as survival_router


app = FastAPI(title=settings.app_name)

# Enhanced CORS configuration for React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "*"  # Allow all for development
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS", "PATCH"],
    allow_headers=["*"],
    expose_headers=["*"],
    max_age=3600,
)

app.include_router(session_router)
app.include_router(quiz_router)
app.include_router(scenario_router)
app.include_router(cognitive_router)
app.include_router(dashboard_router)
app.include_router(survival_router)


@app.on_event("startup")
async def warmup_database_connection() -> None:
    try:
        await client.admin.command("ping")
    except Exception as exc:
        print(f"[startup] MongoDB ping failed: {exc}")


@app.get("/")
async def root() -> dict:
    return {"project": settings.app_name, "status": "running"}


@app.get("/favicon.ico", include_in_schema=False)
async def favicon() -> Response:
	return Response(status_code=204)
