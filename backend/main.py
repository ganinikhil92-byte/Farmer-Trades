import os
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from config import settings
from routes import router as api_router
from admin_routes import router as admin_api_router
from database import init_db
import firebase_config


PRODUCTION_DEFAULT_ORIGINS = [
    "https://farmertrades.com",
    "https://www.farmertrades.com",
    "https://admin.farmertrades.com",
    "https://farmers-trades.web.app",
    "https://farmers-trades-admin.web.app",
]

DEV_DEFAULT_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:5174",
    "http://127.0.0.1:5174",
]


def resolve_cors_origins() -> list[str]:
    """Resolves strict CORS origins without combining wildcard '*' with credentials."""
    raw = os.environ.get("CORS_ALLOWED_ORIGINS", "").strip()
    if raw:
        origins = [o.strip().rstrip("/") for o in raw.split(",") if o.strip() and o.strip() != "*"]
        if origins:
            return origins
    if settings.ENVIRONMENT.lower() == "development":
        return DEV_DEFAULT_ORIGINS + PRODUCTION_DEFAULT_ORIGINS
    return PRODUCTION_DEFAULT_ORIGINS


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Fail closed if running in production with insecure/missing environment configuration
    if settings.is_production():
        config_errors = settings.validate_production_config()
        if config_errors:
            raise RuntimeError(
                "Invalid production environment configuration: " + " | ".join(config_errors)
            )
    # Initialize DB tables and initial seeds
    init_db()
    # Initialize Firebase if credentials provided
    firebase_config.init_firebase()
    yield


app = FastAPI(title="Agro Trades API", lifespan=lifespan)

_cors_origins = resolve_cors_origins()

app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=[
        "Authorization",
        "Content-Type",
        "Accept",
        "Origin",
        "X-Requested-With",
        "Bypass-Tunnel-Reminder",
    ],
)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Returns clean 422 validation errors without exposing internal server details."""
    errors = []
    for err in exc.errors():
        loc = ".".join(str(part) for part in err.get("loc", []) if part != "body")
        errors.append({"field": loc, "message": err.get("msg", "Invalid input")})
    return JSONResponse(
        status_code=422,
        content={"detail": "Invalid request payload.", "errors": errors},
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    """Logs internal errors server-side and returns a generic 500 response."""
    print(f"[INTERNAL ERROR] {request.method} {request.url.path}: {type(exc).__name__}: {exc}")
    return JSONResponse(
        status_code=500,
        content={"detail": "An internal server error occurred."},
    )


app.include_router(api_router, prefix="/api")
app.include_router(admin_api_router, prefix="/api/admin", tags=["Admin Portal"])


@app.get("/")
def read_root():
    return {"message": "Welcome to Agro Trades API - Database & Auth Active"}


if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run("main:app", host="0.0.0.0", port=port, reload=False)
