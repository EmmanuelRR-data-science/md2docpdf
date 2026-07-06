from unittest.mock import AsyncMock

from fastapi.testclient import TestClient

from app.core.db import get_db
from app.core.exceptions import (
    FileTooLargeError,
    PandocConversionError,
    PandocNotInstalledError,
    PDFConversionError,
    PDFConversionNotAvailableError,
)
from app.core.models import UsageLog, User  # noqa: F401
from app.main import app
from app.routers.auth import get_current_user
from app.routers.conversion import get_conversion_service
from app.services.conversion_service import ConversionService

client = TestClient(app)


# Mock del servicio de conversión para tests desacoplados de Pandoc del sistema
class MockConversionService(ConversionService):
    def __init__(self):
        # Evitar inicializar PandocClient real que requiere el binario en el PATH
        pass

    def is_pdf_available(self) -> bool:
        return True

    def convert_document(self, md_content: str, output_format: str = "docx") -> bytes:
        if "simular_error_conversion" in md_content:
            raise PandocConversionError("Fallo inducido de Pandoc.")
        if "simular_pandoc_no_instalado" in md_content:
            raise PandocNotInstalledError("Pandoc no instalado en el host.")
        if "simular_pdf_no_instalado" in md_content:
            raise PDFConversionNotAvailableError("Conversión a PDF no disponible.")
        if "simular_pdf_error" in md_content:
            raise PDFConversionError("Error al intentar compilar PDF.")

        if output_format == "pdf":
            return b"fake_pdf_bytes"
        return b"fake_docx_bytes"


# Mock del usuario autenticado
mock_user = User(
    id="test-user-uuid",
    email="test@domain.com",
    name="Test User",
    google_id="123456789"
)

# Mock de base de datos asíncrona
async def mock_get_db():
    db = AsyncMock()
    yield db

# Inyectar mocks en la aplicación de pruebas
app.dependency_overrides[get_conversion_service] = lambda: MockConversionService()
app.dependency_overrides[get_current_user] = lambda: mock_user
app.dependency_overrides[get_db] = mock_get_db


def test_status_endpoint():
    """Valida que el endpoint de status retorne la salud de las dependencias."""
    response = client.get("/api/v1/status")
    assert response.status_code == 200
    json_data = response.json()
    assert "pandoc_available" in json_data
    assert "pdf_available" in json_data
    assert json_data["pdf_available"] is True


def test_convert_endpoint_docx_success():
    """Valida la conversión exitosa de un archivo .md a docx."""
    file_content = "# Documento de Prueba\nContenido básico.".encode()
    response = client.post(
        "/api/v1/convert?format=docx",
        files={"file": ("test.md", file_content, "text/markdown")}
    )
    assert response.status_code == 200
    assert response.content == b"fake_docx_bytes"
    assert "Content-Disposition" in response.headers
    assert "test.docx" in response.headers["Content-Disposition"]
    assert response.headers["content-type"] == (
        "application/vnd.openxmlformats-officedocument"
        ".wordprocessingml.document"
    )


def test_convert_endpoint_pdf_success():
    """Valida la conversión exitosa de un archivo .md a pdf."""
    file_content = "# Documento de Prueba\nContenido básico.".encode()
    response = client.post(
        "/api/v1/convert?format=pdf",
        files={"file": ("test.md", file_content, "text/markdown")}
    )
    assert response.status_code == 200
    assert response.content == b"fake_pdf_bytes"
    assert "Content-Disposition" in response.headers
    assert "test.pdf" in response.headers["Content-Disposition"]
    assert response.headers["content-type"] == "application/pdf"


def test_convert_endpoint_invalid_format():
    """Valida que retorne error si el formato no es docx ni pdf."""
    file_content = b"Texto sin formato especial."
    response = client.post(
        "/api/v1/convert?format=invalid",
        files={"file": ("test.md", file_content, "text/markdown")}
    )
    assert response.status_code == 400
    json_data = response.json()
    assert json_data["status"] == "error"
    assert "formato de salida" in json_data["message"]


def test_convert_endpoint_invalid_extension():
    """Valida que falle si la extensión no es .md."""
    file_content = b"Texto sin formato especial."
    response = client.post(
        "/api/v1/convert",
        files={"file": ("test.txt", file_content, "text/plain")}
    )
    assert response.status_code == 400
    json_data = response.json()
    assert json_data["status"] == "error"
    assert "extensión '.md'" in json_data["message"]


def test_convert_endpoint_error_too_large():
    """Valida la respuesta del servidor cuando el archivo excede el tamaño máximo."""
    original_service = app.dependency_overrides[get_conversion_service]

    class LargeFileMockService(MockConversionService):
        def convert_document(
            self, md_content: str, output_format: str = "docx"
        ) -> bytes:
            raise FileTooLargeError("El archivo supera el tamaño máximo.")

    app.dependency_overrides[get_conversion_service] = lambda: LargeFileMockService()

    try:
        response = client.post(
            "/api/v1/convert",
            files={"file": ("test.md", b"# Titulo", "text/markdown")}
        )
        assert response.status_code == 413
        json_data = response.json()
        assert json_data["status"] == "error"
        assert "supera el tamaño" in json_data["message"]
    finally:
        # Restaurar mock original
        app.dependency_overrides[get_conversion_service] = original_service


def test_convert_endpoint_conversion_error():
    """Valida el manejo de error cuando Pandoc falla."""
    response = client.post(
        "/api/v1/convert",
        files={
            "file": (
                "test.md",
                b"simular_error_conversion",
                "text/markdown"
            )
        }
    )
    assert response.status_code == 422
    json_data = response.json()
    assert json_data["status"] == "error"
    assert "Fallo inducido de Pandoc" in json_data["message"]


def test_convert_endpoint_pandoc_missing_error():
    """Valida el manejo de error cuando Pandoc no está instalado en el sistema."""
    response = client.post(
        "/api/v1/convert",
        files={
            "file": (
                "test.md",
                b"simular_pandoc_no_instalado",
                "text/markdown"
            )
        }
    )
    assert response.status_code == 503
    json_data = response.json()
    assert json_data["status"] == "error"
    assert "Pandoc no instalado" in json_data["message"]


def test_convert_endpoint_pdf_missing_error():
    """Valida el manejo de error cuando la conversión a PDF no está disponible."""
    response = client.post(
        "/api/v1/convert?format=pdf",
        files={
            "file": (
                "test.md",
                b"simular_pdf_no_instalado",
                "text/markdown"
            )
        }
    )
    assert response.status_code == 503
    json_data = response.json()
    assert json_data["status"] == "error"
    assert "PDF no disponible" in json_data["message"]


def test_convert_endpoint_pdf_compile_error():
    """Valida el manejo de error cuando LibreOffice falla al compilar PDF."""
    response = client.post(
        "/api/v1/convert?format=pdf",
        files={
            "file": (
                "test.md",
                b"simular_pdf_error",
                "text/markdown"
            )
        }
    )
    assert response.status_code == 422
    json_data = response.json()
    assert json_data["status"] == "error"
    assert "Error al intentar compilar PDF" in json_data["message"]
