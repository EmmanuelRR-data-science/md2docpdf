from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import declarative_base

from app.core.config import settings

# 1. Crear el Engine asíncrono para PostgreSQL
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=False,
    future=True,
    pool_pre_ping=True  # Detecta conexiones desconectadas preventivamente
)

# 2. Configurar el Session Factory asíncrono
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False
)

# 3. Declaración base para modelos de datos
Base = declarative_base()


# 4. Proveedor de sesión de base de datos para inyección de dependencias
async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Generador de sesión asíncrona de base de datos para FastAPI."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
