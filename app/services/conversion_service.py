import os
import uuid

from app.clients.libreoffice_client import LibreOfficeClient
from app.clients.pandoc_client import PandocClient
from app.core.config import logger, settings
from app.core.exceptions import MarkdownConverterError
from app.services.markdown_processor import MarkdownProcessor


class ConversionService:
    """Servicio encargado de gestionar el flujo completo de conversión de documentos."""

    def __init__(
        self,
        pandoc_client: PandocClient | None = None,
        libreoffice_client: LibreOfficeClient | None = None
    ):
        # Si no se inyecta, se inicializa por defecto (validando instalación de Pandoc)
        self.pandoc_client = pandoc_client or PandocClient()
        self.libreoffice_client = libreoffice_client or LibreOfficeClient()

    def is_pdf_available(self) -> bool:
        """Indica si el convertidor PDF (LibreOffice) está disponible."""
        return self.libreoffice_client.is_available

    def convert_document(self, md_content: str, output_format: str = "docx") -> bytes:
        """Procesa el contenido Markdown y genera el documento final (Word o PDF).

        Args:
            md_content: Texto Markdown original.
            output_format: Formato de salida ("docx" o "pdf").

        Returns:
            Bytes del documento generado.

        Raises:
            MarkdownConverterError: Si ocurre algún error en las etapas del flujo.
        """
        # Step 1: Preprocesamiento del Markdown (imágenes y árboles de directorios)
        processed_md = MarkdownProcessor.preprocess(md_content)

        # Generar nombres de archivo únicos para evitar colisiones concurrentes
        unique_id = uuid.uuid4().hex
        md_filename = f"temp_{unique_id}.md"
        docx_filename = f"temp_{unique_id}.docx"

        md_path = os.path.join(settings.TEMP_DIR, md_filename)
        docx_path = os.path.join(settings.TEMP_DIR, docx_filename)
        pdf_path = None

        try:
            # Escribir el Markdown limpio en el archivo temporal local
            logger.info(f"Guardando archivo temporal Markdown en: {md_path}")
            with open(md_path, "w", encoding="utf-8") as f:
                f.write(processed_md)

            # Invocar al cliente de Pandoc para generar el Word intermedio
            self.pandoc_client.convert_md_to_docx(md_path, docx_path)

            if not os.path.exists(docx_path):
                logger.error(
                    f"El archivo Word resultante no fue creado en: {docx_path}"
                )
                raise MarkdownConverterError(
                    "El proceso de conversión finalizó pero el archivo de "
                    "salida no fue generado."
                )

            # Si el formato solicitado es PDF, llamar a LibreOffice para compilar
            if output_format.lower() == "pdf":
                pdf_path = self.libreoffice_client.convert_docx_to_pdf(
                    docx_path, settings.TEMP_DIR
                )
                logger.info(f"Leyendo bytes del PDF convertido: {pdf_path}")
                with open(pdf_path, "rb") as f:
                    file_bytes = f.read()
            else:
                # Leer el archivo docx convertido en memoria
                logger.info(f"Leyendo bytes del Word convertido: {docx_path}")
                with open(docx_path, "rb") as f:
                    file_bytes = f.read()

            return file_bytes

        finally:
            # Limpieza absoluta de archivos temporales generados en el disco
            self._cleanup_file(md_path)
            self._cleanup_file(docx_path)
            if pdf_path:
                self._cleanup_file(pdf_path)

    def _cleanup_file(self, path: str) -> None:
        """Remueve de manera segura un archivo del disco si existe."""
        if os.path.exists(path):
            try:
                os.remove(path)
                logger.info(f"Archivo temporal eliminado correctamente: {path}")
            except Exception as e:
                logger.warning(
                    f"No se pudo eliminar el archivo temporal {path}: {e}"
                )
