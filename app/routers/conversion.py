import pathlib

from fastapi import APIRouter, Depends, File, Query, UploadFile
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import logger, settings
from app.core.db import get_db
from app.core.exceptions import FileTooLargeError, InvalidMarkdownError
from app.core.models import UsageLog, User
from app.routers.auth import get_current_user
from app.services.conversion_service import ConversionService

router = APIRouter(prefix="/api/v1")


def get_conversion_service() -> ConversionService:
    """Proveedor del servicio de conversión para inyección de dependencias."""
    return ConversionService()


@router.get("/status")
async def get_status(
    service: ConversionService = Depends(get_conversion_service)
) -> dict:
    """Retorna la disponibilidad de las herramientas de conversión en el servidor."""
    return {
        "pandoc_available": True,  # Si la app corre, Pandoc ya se validó
        "pdf_available": service.is_pdf_available()
    }


@router.post("/convert")
async def convert_markdown(
    file: UploadFile = File(...),
    format: str = Query("docx", description="Formato de salida: docx o pdf"),
    service: ConversionService = Depends(get_conversion_service),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Response:
    """Carga un archivo .md y retorna el documento convertido (Word o PDF)."""
    logger.info(
        f"Conversión comercial para {current_user.email} - archivo {file.filename} "
        f"(Formato solicitado: {format})"
    )

    # Validar que el formato de salida sea soportado
    out_format = format.lower().strip()
    if out_format not in ("docx", "pdf"):
        logger.error(f"Formato no soportado solicitado: {format}")
        raise InvalidMarkdownError(
            "El formato de salida solicitado debe ser 'docx' o 'pdf'."
        )

    # Validación 1: Verificar la extensión del archivo de entrada
    filename = file.filename or "documento.md"
    file_path = pathlib.Path(filename)
    if file_path.suffix.lower() != ".md":
        logger.error(f"Extensión inválida: {file_path.suffix}")
        raise InvalidMarkdownError(
            "El archivo cargado debe tener una extensión '.md'."
        )

    # Validación 2: Validar el tamaño del archivo
    file_size = getattr(file, "size", None)

    if file_size is None:
        contents = await file.read()
        file_size = len(contents)
        await file.seek(0)
    else:
        contents = None

    logger.info(f"Tamaño del archivo recibido: {file_size} bytes")
    if file_size > settings.MAX_FILE_SIZE:
        logger.error(
            f"Archivo excede el límite: {file_size} > {settings.MAX_FILE_SIZE}"
        )
        raise FileTooLargeError(
            f"El archivo es demasiado grande. El límite es de "
            f"{settings.MAX_FILE_SIZE // (1024 * 1024)} MB."
        )

    if contents is None:
        contents = await file.read()

    # Decodificar el archivo a texto UTF-8
    try:
        md_text = contents.decode("utf-8")
    except UnicodeDecodeError as e:
        logger.error(f"Fallo al decodificar archivo a UTF-8: {e}")
        raise InvalidMarkdownError(
            "El archivo subido no está codificado en texto plano UTF-8 válido."
        ) from e

    # Ejecutar la conversión
    file_bytes = service.convert_document(md_text, output_format=out_format)

    # Registrar la auditoría de uso en la base de datos
    try:
        log = UsageLog(
            user_id=current_user.id,
            format=out_format,
            file_size=file_size
        )
        db.add(log)
        await db.commit()
        logger.info(f"Auditoría registrada para conversión de {current_user.email}")
    except Exception as e:
        logger.error(f"No se pudo guardar la auditoría de conversión en BD: {e}")
        # No bloqueamos la descarga del usuario si falla la auditoría temporalmente
        await db.rollback()

    # Generar un nombre de salida seguro
    original_stem = file_path.stem
    safe_stem = "".join(
        c for c in original_stem if c.isalnum() or c in (" ", "-", "_")
    ).strip()
    if not safe_stem:
        safe_stem = "documento"

    # Definir nombre de archivo y tipo MIME correspondientes
    if out_format == "pdf":
        output_filename = f"{safe_stem}.pdf"
        media_type = "application/pdf"
    else:
        output_filename = f"{safe_stem}.docx"
        media_type = (
            "application/vnd.openxmlformats-officedocument"
            ".wordprocessingml.document"
        )

    logger.info(f"Retornando archivo convertido como: {output_filename}")

    headers = {
        "Content-Disposition": f'attachment; filename="{output_filename}"',
        "Access-Control-Expose-Headers": "Content-Disposition"
    }

    return Response(
        content=file_bytes,
        media_type=media_type,
        headers=headers
    )
