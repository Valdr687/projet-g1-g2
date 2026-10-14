from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

# Import database initialization
from database.init_db import create_db_and_tables

# Import routers
from service import security
from account import routers as account_router
from quota import routers as quota_router
from conversations import routers as conversations_router
from documents import routers as documents_router
from admin import routers as admin_router

# Import shared rate limiter
from config import limiter

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Verify the migrated schema and initialize the default groups
    create_db_and_tables()
    yield


app = FastAPI(lifespan=lifespan)

# Rate limiting (H2 fix)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(SlowAPIMiddleware)

# CORS — restrict to your frontend origin (H1 fix)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["*"],
)

# Include routers
app.include_router(security.router, tags=["security"])
app.include_router(account_router.router, prefix="/account", tags=["account"])
app.include_router(quota_router.router, prefix="/account", tags=["quota"])
app.include_router(conversations_router.router, prefix="/conversations", tags=["conversations"])
app.include_router(documents_router.router, prefix="/documents", tags=["documents"])
app.include_router(admin_router.public_router, tags=["config"])
app.include_router(admin_router.router, prefix="/admin", tags=["admin"])
