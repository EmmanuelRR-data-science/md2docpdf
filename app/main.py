import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

import app.core.models  # noqa: F401
from app.core.config import logger, settings
from app.core.db import Base, engine
from app.core.exceptions import (
    AuthenticationError,
    FileTooLargeError,
    InvalidMarkdownError,
    MarkdownConverterError,
    PandocConversionError,
    PandocNotInstalledError,
    PDFConversionError,
    PDFConversionNotAvailableError,
)
from app.routers.auth import router as auth_router
from app.routers.conversion import router as conversion_router


@asynccontextmanager
async def lifespan(app_instance: FastAPI):
    """Gestor de ciclo de vida para inicializar dependencias (Base de Datos)."""
    logger.info("Inicializando tablas de base de datos asíncronas...")
    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        logger.info("Base de datos inicializada correctamente.")
    except Exception as e:
        logger.error(f"Fallo al conectar e inicializar base de datos: {e}")
    yield
    logger.info("Apagando aplicación...")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.API_VERSION,
    description="API de conversión de archivos Markdown a Word/PDF (Micro-SaaS)",
    lifespan=lifespan
)

# Configurar middleware CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Configuración del Manejo Global de Errores (User-Centric)
@app.exception_handler(MarkdownConverterError)
async def markdown_converter_exception_handler(
    request: Request, exc: MarkdownConverterError
) -> JSONResponse:
    """Manejador para excepciones controladas de la aplicación."""
    status_code = 500

    if isinstance(exc, FileTooLargeError):
        status_code = 413
    elif isinstance(exc, InvalidMarkdownError):
        status_code = 400
    elif isinstance(exc, (PandocConversionError, PDFConversionError)):
        status_code = 422
    elif isinstance(exc, (PandocNotInstalledError, PDFConversionNotAvailableError)):
        status_code = 503
    elif isinstance(exc, AuthenticationError):
        status_code = 401

    logger.error(
        f"Excepción controlada capturada [{exc.__class__.__name__}]: {exc.message}"
    )

    return JSONResponse(
        status_code=status_code,
        content={
            "status": "error",
            "message": exc.message
        }
    )


@app.exception_handler(Exception)
async def general_exception_handler(
    request: Request, exc: Exception
) -> JSONResponse:
    """Manejador para cualquier otra excepción no controlada."""
    logger.exception(
        f"Excepción no controlada en {request.url.path}: {exc}"
    )

    return JSONResponse(
        status_code=500,
        content={
            "status": "error",
            "message": (
                "Ocurrió un error inesperado al procesar el archivo. "
                "Por favor, inténtelo de nuevo en unos momentos o contacte "
                "con soporte si el problema persiste."
            )
        }
    )


# Registrar los routers de la API
app.include_router(auth_router)
app.include_router(conversion_router)

# Montar el frontend estático al final
static_dir = os.path.join(os.path.dirname(__file__), "static")
if not os.path.exists(static_dir):
    os.makedirs(static_dir, exist_ok=True)

app.mount("/", StaticFiles(directory=static_dir, html=True), name="static")

logger.info("Aplicación FastAPI iniciada correctamente.")
