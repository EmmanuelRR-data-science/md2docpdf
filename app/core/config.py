import logging
import os

from dotenv import load_dotenv
from pydantic import BaseModel

# Cargar el archivo .env si existe en el directorio raíz
load_dotenv()

# Configurar el Logger Central
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.StreamHandler()
    ]
)

logger = logging.getLogger("app-md-word")


class Settings(BaseModel):
    # Nombre de la aplicación
    APP_NAME: str = "Markdown to Word/PDF Converter"

    # Versión de la API
    API_VERSION: str = "v1"

    # Host y Puerto
    HOST: str = os.getenv("HOST", "0.0.0.0")
    PORT: int = int(os.getenv("PORT", "8000"))

    # Tamaño máximo de archivo permitido (en bytes) - por defecto 10 MB
    MAX_FILE_SIZE: int = int(os.getenv("MAX_FILE_SIZE", str(10 * 1024 * 1024)))

    # Directorio temporal de procesamiento
    TEMP_DIR: str = os.getenv(
        "TEMP_DIR",
        os.path.join(
            os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
            "temp_files"
        )
    )

    # Base de Datos PostgreSQL
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        "postgresql+asyncpg://postgres:postgres@db:5432/md2docpdf"
    )

    # Google Cloud Console OAuth2 Credentials
    GOOGLE_CLIENT_ID: str = os.getenv("GOOGLE_CLIENT_ID", "")
    GOOGLE_CLIENT_SECRET: str = os.getenv("GOOGLE_CLIENT_SECRET", "")
    GOOGLE_REDIRECT_URI: str = os.getenv(
        "GOOGLE_REDIRECT_URI",
        "http://localhost:8090/api/v1/auth/callback"
    )

    # Autenticación JWT de Sesión
    JWT_SECRET: str = os.getenv(
        "JWT_SECRET",
        "supersecretjwttokentestkey1234567890abcdef"
    )
    JWT_ALGORITHM: str = os.getenv("JWT_ALGORITHM", "HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(
        os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "1440")
    )


# Crear la carpeta de archivos temporales si no existe
settings = Settings()
if not os.path.exists(settings.TEMP_DIR):
    os.makedirs(settings.TEMP_DIR, exist_ok=True)

logger.info(
    f"Configuraciones cargadas. Carpeta temporal: {settings.TEMP_DIR}"
)
