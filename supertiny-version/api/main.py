import os
import time
from contextlib import asynccontextmanager

import redis.asyncio as redis
from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi_limiter import FastAPILimiter
from fastapi_limiter.depends import RateLimiter

from api.config import DEFAULT_RL, REDIS_URL
from api.logging_config import setup_logging, get_logger
from api.routers.admin import router as admin_router
from api.routers.auth import router as auth_router
from api.routers.tabular_regressor import router as tabular_regressor_router
from api.schemas.main_schemas import WelcomeResponse, HealthResponse
from api.security.config import DEFAULT_CSP
from api.security.limiter import real_ip
from api.version import __version__


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Configurar logging al inicio
    setup_logging()
    logger = get_logger("webpredictor.startup")
    logger.info("Application starting", extra={"version": __version__})
    
    r = redis.from_url(REDIS_URL, encoding="utf-8", decode_responses=True)
    await FastAPILimiter.init(r, identifier=real_ip)
    logger.info("Redis and FastAPILimiter initialized", extra={"redis_url": REDIS_URL})
    
    yield
    
    logger.info("Application shutting down")
    if FastAPILimiter.redis:
        await FastAPILimiter.redis.close()
        logger.info("Redis connection closed")


app = FastAPI(
    title="WebPredictor API (Tiny)",
    version=__version__,
    lifespan=lifespan,
    default_response_class=JSONResponse,
    docs_url="/docs",
    redoc_url=None,
    contact={
        "name": "Javier Castellano Soria",
        "email": "webpredictorapi@example.com",
    },
    license_info={
        "name": "MIT",
        "url": "https://opensource.org/licenses/MIT",
    },
)

# Mount frontend static files
frontend_dir = os.path.join(os.path.dirname(__file__), "../frontend")
frontend_dir = os.path.abspath(frontend_dir)
if os.path.isdir(frontend_dir):
    app.mount("/frontend", StaticFiles(directory=frontend_dir, html=True), name="frontend")


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Strict-Transport-Security"] = (
        "max-age=63072000; includeSubDomains; preload"
    )
    if "Content-Security-Policy" not in response.headers:
        response.headers["Content-Security-Policy"] = DEFAULT_CSP
    return response


@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Middleware para loggear todas las requests HTTP."""
    logger = get_logger("webpredictor.requests")
    start_time = time.time()
    
    # Log de request entrante
    logger.info(
        "Request started",
        extra={
            "method": request.method,
            "path": request.url.path,
            "client_ip": request.client.host if request.client else "unknown",
            "user_agent": request.headers.get("user-agent", "unknown"),
        }
    )
    
    # Procesar request
    response = await call_next(request)
    
    # Calcular duración
    duration_ms = round((time.time() - start_time) * 1000, 2)
    
    # Log de request completada con detalles
    logger.info(
        "Request completed",
        extra={
            "method": request.method,
            "path": request.url.path,
            "status_code": response.status_code,
            "duration_ms": duration_ms,
            "client_ip": request.client.host if request.client else "unknown",
        }
    )
    
    return response


@app.get("/favicon.ico")
async def favicon():
    fav_path = os.path.join(frontend_dir, "favicon.png")
    if os.path.exists(fav_path):
        return FileResponse(fav_path)
    return JSONResponse(status_code=404, content={"detail": "Not found"})


@app.get(
    "/",
    response_model=WelcomeResponse,
    dependencies=[Depends(RateLimiter(times=DEFAULT_RL[0], seconds=DEFAULT_RL[1]))],
)
def root():
    return WelcomeResponse(
        message="WebPredictor API (Tiny Edition)",
        version=__version__,
    )


@app.get(
    "/health",
    response_model=HealthResponse,
    dependencies=[Depends(RateLimiter(times=DEFAULT_RL[0], seconds=DEFAULT_RL[1]))],
)
def health():
    return HealthResponse(status="ok", version=__version__)


app.include_router(auth_router)
app.include_router(admin_router)
app.include_router(tabular_regressor_router)
