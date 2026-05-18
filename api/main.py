"""FastAPI application — fixed CORS, WS, simulation startup."""
import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from prometheus_fastapi_instrumentator import Instrumentator

from api.config import get_settings
from api.logging_config import setup_logging, get_logger
from api.db.session import init_db, close_db
from api.routes import orders, agents, zones, metrics, auth
from api.ws.agent_stream import agent_stream_endpoint, start_simulation, stop_simulation

setup_logging()
logger = get_logger(__name__)
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("app_starting", env=settings.env)
    await init_db()
    logger.info("database_initialized")
    await start_simulation()
    yield
    logger.info("app_shutting_down")
    await stop_simulation()
    await close_db()
    logger.info("app_shutdown_complete")


app = FastAPI(
    title="Last-Mile Delivery Route Optimizer",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# ── CORS — wide open for dev/demo ─────────────────────────────────────────────
from starlette.applications import Starlette
from starlette.routing import WebSocketRoute

# CORS for HTTP routes only
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Prometheus ─────────────────────────────────────────────────────────────────
Instrumentator(
    should_group_status_codes=True,
    should_ignore_untemplated=True,
    excluded_handlers=["/metrics", "/health"],
).instrument(app).expose(app, endpoint="/metrics", include_in_schema=False)


# ── Request ID middleware ──────────────────────────────────────────────────────
@app.middleware("http")
async def add_request_id(request: Request, call_next):
    import uuid, structlog
    req_id = str(uuid.uuid4())[:8]
    structlog.contextvars.bind_contextvars(request_id=req_id)
    response = await call_next(request)
    response.headers["X-Request-ID"] = req_id
    structlog.contextvars.clear_contextvars()
    return response


# ── Global error handler ───────────────────────────────────────────────────────
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error("unhandled_exception", path=str(request.url), error=str(exc))
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


# ── Routers ────────────────────────────────────────────────────────────────────
app.include_router(auth.router,    prefix="/auth",    tags=["Auth"])
app.include_router(orders.router,  prefix="/orders",  tags=["Orders"])
app.include_router(agents.router,  prefix="/agents",  tags=["Agents"])
app.include_router(zones.router,   prefix="/zones",   tags=["Zones"])
app.include_router(metrics.router, prefix="/metrics", tags=["Metrics"])

# WebSocket mounted OUTSIDE CORS middleware — no auth, no CORS check
ws_app = Starlette(routes=[
    WebSocketRoute("/agents", agent_stream_endpoint)
])
app.mount("/ws", ws_app)

# ── Health ─────────────────────────────────────────────────────────────────────
@app.get("/health", include_in_schema=False)
async def health():
    return {"status": "ok", "env": settings.env}

@app.get("/", include_in_schema=False)
async def root():
    return {"service": "last-mile-optimizer", "version": "1.0.0"}
