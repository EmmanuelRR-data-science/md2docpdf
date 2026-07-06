import shutil
import subprocess

from app.core.config import logger
from app.core.exceptions import PandocConversionError, PandocNotInstalledError


class PandocClient:
    """Cliente para interactuar con la herramienta Pandoc a nivel de sistema."""

    def __init__(self):
        self._verify_pandoc_installation()

    def _verify_pandoc_installation(self) -> None:
        """Verifica que el binario de pandoc esté disponible en el PATH del sistema."""
        pandoc_path = shutil.which("pandoc")
        if not pandoc_path:
            logger.error("Pandoc no se encuentra en el PATH del sistema.")
            raise PandocNotInstalledError(
                "El motor de conversión (Pandoc) no está instalado o "
                "no está disponible en el PATH del sistema."
            )
        try:
            # Ejecuta 'pandoc --version' para verificar funcionamiento
            result = subprocess.run(
                ["pandoc", "--version"],
                capture_output=True,
                text=True,
                check=True
            )
            logger.info(
                f"Pandoc detectado correctamente: {result.stdout.splitlines()[0]}"
            )
        except (subprocess.SubprocessError, FileNotFoundError) as e:
            logger.error(f"Fallo al ejecutar pandoc --version: {e}")
            raise PandocNotInstalledError(
                "No se pudo inicializar Pandoc correctamente."
            ) from e

    def convert_md_to_docx(self, md_path: str, docx_path: str) -> None:
        """Convierte un archivo Markdown temporal a formato Word (.docx) usando Pandoc.

        Args:
            md_path: Ruta absoluta al archivo .md de entrada.
            docx_path: Ruta absoluta al archivo .docx de salida.

        Raises:
            PandocConversionError: Si ocurre un fallo durante la conversión.
        """
        try:
            logger.info(f"Iniciando conversión de {md_path} a {docx_path}")
            # Ejecutamos Pandoc sin shell=True para evitar inyección de OS
            result = subprocess.run(
                ["pandoc", md_path, "-o", docx_path],
                capture_output=True,
                text=True,
                check=False  # Capturaremos el código de retorno manualmente
            )
            if result.returncode != 0:
                logger.error(
                    f"Pandoc terminó con código {result.returncode}. "
                    f"stderr: {result.stderr}"
                )
                raise PandocConversionError(
                    "Ocurrió un error en el procesador de documentos al intentar "
                    "generar el archivo Word (.docx)."
                )
            logger.info("Conversión de Pandoc completada exitosamente.")
        except Exception as e:
            if not isinstance(e, PandocConversionError):
                logger.exception("Error inesperado en subprocess.run llamando a pandoc")
                raise PandocConversionError(
                    "Ocurrió un problema inesperado al ejecutar el motor de conversión."
                ) from e
            raise
