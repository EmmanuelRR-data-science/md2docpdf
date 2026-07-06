import os
import shutil
import subprocess

from app.core.config import logger
from app.core.exceptions import PDFConversionError


class LibreOfficeClient:
    """Cliente para interactuar con LibreOffice en modo Headless."""

    def __init__(self):
        self.soffice_path = self._detect_soffice_binary()
        self.is_available = self.soffice_path is not None

        if self.is_available:
            logger.info(
                f"LibreOffice detectado correctamente en: {self.soffice_path}"
            )
        else:
            logger.warning(
                "LibreOffice no detectado. La conversión a PDF no "
                "estará disponible en este entorno local."
            )

    def _detect_soffice_binary(self) -> str | None:
        """Busca el ejecutable de LibreOffice ('soffice') en el sistema."""
        # 1. Buscar en el PATH usando shutil
        for binary in ["soffice", "libreoffice", "soffice.exe"]:
            path = shutil.which(binary)
            if path:
                return path

        # 2. Rutas habituales de instalación en Windows
        if os.name == "nt":
            default_paths = [
                r"C:\Program Files\LibreOffice\program\soffice.exe",
                r"C:\Program Files (x86)\LibreOffice\program\soffice.exe"
            ]
            for path in default_paths:
                if os.path.exists(path):
                    return path

        return None

    def convert_docx_to_pdf(self, docx_path: str, output_dir: str) -> str:
        """Convierte un archivo .docx a .pdf usando LibreOffice en modo headless.

        Args:
            docx_path: Ruta absoluta al archivo de Word .docx de entrada.
            output_dir: Directorio absoluto donde se guardará el PDF de salida.

        Returns:
            La ruta absoluta al archivo PDF generado.

        Raises:
            PDFConversionError: Si LibreOffice falla o no está disponible.
        """
        if not self.is_available or not self.soffice_path:
            raise PDFConversionError(
                "La conversión a PDF no está configurada o disponible en el "
                "servidor. Por favor, descargue en formato Word (.docx)."
            )

        logger.info(
            f"Compilando PDF headless: {docx_path} -> directiorio {output_dir}"
        )

        try:
            # Comando de LibreOffice para conversión headless de docx a pdf:
            # soffice --headless --convert-to pdf --outdir [output_dir] [docx_path]
            result = subprocess.run(
                [
                    self.soffice_path,
                    "--headless",
                    "--convert-to",
                    "pdf",
                    "--outdir",
                    output_dir,
                    docx_path
                ],
                capture_output=True,
                text=True,
                check=False  # Analizamos el código de retorno manualmente
            )

            if result.returncode != 0:
                logger.error(
                    f"LibreOffice falló con código {result.returncode}. "
                    f"stderr: {result.stderr}"
                )
                raise PDFConversionError(
                    "Ocurrió un error al compilar el documento Word a PDF "
                    "dentro del motor de documentos."
                )

            # LibreOffice genera un pdf con el mismo nombre pero extensión pdf
            basename = os.path.basename(docx_path)
            pdf_filename = os.path.splitext(basename)[0] + ".pdf"
            expected_pdf_path = os.path.join(output_dir, pdf_filename)

            if not os.path.exists(expected_pdf_path):
                logger.error(
                    f"LibreOffice no reportó fallos, pero el archivo "
                    f"PDF esperado no existe en: {expected_pdf_path}"
                )
                raise PDFConversionError(
                    "El archivo PDF de salida no pudo ser localizado tras la "
                    "conversión."
                )

            logger.info(f"PDF generado con éxito: {expected_pdf_path}")
            return expected_pdf_path

        except Exception as e:
            if not isinstance(e, PDFConversionError):
                logger.exception("Error inesperado al ejecutar LibreOffice CLI")
                raise PDFConversionError(
                    "Ocurrió un error inesperado al intentar compilar el "
                    "documento en formato PDF."
                ) from e
            raise
