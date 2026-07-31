from app.api.routes.alerts import router as alerts_router
from app.api.routes.auth import router as auth_router
from app.api.routes.events import router as events_router
from app.api.routes.health import router as health_router
from app.api.routes.logs import router as logs_router
from app.api.routes.stats import router as stats_router

__all__ = [
    "alerts_router",
    "auth_router",
    "events_router",
    "health_router",
    "logs_router",
    "stats_router",
]
