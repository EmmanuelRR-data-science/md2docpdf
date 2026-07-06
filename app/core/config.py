import logging
import os

from pydantic import BaseModel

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
    APP_NAME: str = "Markdown to Word Converter"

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


# Crear la carpeta de archivos temporales si no existe
settings = Settings()
if not os.path.exists(settings.TEMP_DIR):
    os.makedirs(settings.TEMP_DIR, exist_ok=True)

logger.info(
    f"Configuraciones cargadas. Carpeta temporal: {settings.TEMP_DIR}"
)

