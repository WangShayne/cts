from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import get_settings
from app.api import projects, documents, requirements, testcases, signals, auth

settings = get_settings()


async def _create_default_admin():
    """Create a default admin user on first startup if none exists."""
    import logging
    from sqlalchemy import select
    from app.database import async_session_factory
    from app.models.user import User, UserRole
    from app.utils.auth import get_password_hash

    logger = logging.getLogger(__name__)
    async with async_session_factory() as db:
        result = await db.execute(select(User).where(User.role == UserRole.ADMIN).limit(1))
        if result.scalar_one_or_none() is None:
            admin = User(
                username="admin",
                email="admin@cts.local",
                full_name="系统管理员",
                hashed_password=get_password_hash("admin123"),
                role=UserRole.ADMIN,
            )
            db.add(admin)
            await db.commit()
            logger.info("默认管理员已创建: admin / admin123")


async def _init_db():
    """Create all tables and the pgvector extension on first startup."""
    from sqlalchemy import text
    from app.database import engine, Base
    import app.models  # noqa: F401 - ensure models are loaded

    async with engine.begin() as conn:
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        await conn.run_sync(Base.metadata.create_all)


@asynccontextmanager
async def lifespan(app: FastAPI):
    import os, logging
    logger = logging.getLogger(__name__)
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    try:
        await _init_db()
        logger.info("数据库表初始化完成")
        await _create_default_admin()
    except Exception as e:
        logger.warning(f"数据库初始化异常: {e}")
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api/auth", tags=["认证"])
app.include_router(projects.router, prefix="/api/projects", tags=["项目管理"])
app.include_router(documents.router, prefix="/api/documents", tags=["文档管理"])
app.include_router(requirements.router, prefix="/api/requirements", tags=["需求管理"])
app.include_router(testcases.router, prefix="/api/testcases", tags=["测试用例"])
app.include_router(signals.router, prefix="/api/signals", tags=["信号管理"])


@app.get("/api/health")
async def health_check():
    return {"status": "healthy", "version": settings.APP_VERSION}
