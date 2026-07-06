class MarkdownConverterError(Exception):
    """Excepción base para todos los errores de la aplicación."""
    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class PandocNotInstalledError(MarkdownConverterError):
    """Excepción lanzada cuando Pandoc no está instalado en el sistema."""
    def __init__(
        self,
        message: str = "El motor de conversión Pandoc no está instalado."
    ):
        super().__init__(message)


class PandocConversionError(MarkdownConverterError):
    """Excepción lanzada cuando falla la conversión de Pandoc."""
    def __init__(
        self,
        message: str = "Error al intentar convertir el documento con Pandoc."
    ):
        super().__init__(message)


class InvalidMarkdownError(MarkdownConverterError):
    """Excepción lanzada cuando el archivo Markdown no es válido o está corrupto."""
    def __init__(
        self,
        message: str = "El archivo proporcionado no es un Markdown válido."
    ):
        super().__init__(message)


class FileTooLargeError(MarkdownConverterError):
    """Excepción lanzada cuando el archivo excede el tamaño máximo permitido."""
    def __init__(
        self,
        message: str = "El archivo supera el tamaño máximo permitido."
    ):
        super().__init__(message)


class PDFConversionNotAvailableError(MarkdownConverterError):
    """Excepción lanzada cuando la conversión a PDF no está disponible."""
    def __init__(
        self,
        message: str = "La conversión a PDF no está disponible en este servidor."
    ):
        super().__init__(message)


class PDFConversionError(MarkdownConverterError):
    """Excepción lanzada cuando falla la conversión a PDF."""
    def __init__(
        self,
        message: str = "Error al intentar compilar el PDF con LibreOffice."
    ):
        super().__init__(message)


class AuthenticationError(MarkdownConverterError):
    """Excepción lanzada cuando falla la autenticación (Google o JWT)."""
    def __init__(
        self,
        message: str = (
            "No se pudo autenticar la sesión. Por favor, "
            "inicia sesión de nuevo."
        )
    ):
        super().__init__(message)

