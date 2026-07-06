import pytest

from app.core.exceptions import InvalidMarkdownError
from app.services.markdown_processor import MarkdownProcessor


def test_clean_images_no_images():
    """Verifica que el texto sin imágenes no sea alterado."""
    text = "# Título del Documento\n\nEste es un párrafo de texto normal."
    result = MarkdownProcessor.clean_images(text)
    assert result == text


def test_clean_images_standard():
    """Verifica el reemplazo de una imagen Markdown estándar."""
    text = "Texto antes ![Logo Google](https://google.com/logo.png) texto después."
    result = MarkdownProcessor.clean_images(text)
    assert "\n[Imagen: Logo Google - https://google.com/logo.png]\n" in result
    assert "![" not in result


def test_clean_images_with_title():
    """Verifica que se remueva y procese la imagen aun con título opcional."""
    text = (
        "Imagen con título: ![Mi Foto](https://domain.com/me.jpg 'Foto Perfil')"
    )
    result = MarkdownProcessor.clean_images(text)
    assert "\n[Imagen: Mi Foto - https://domain.com/me.jpg]\n" in result
    assert "Foto Perfil" not in result


def test_clean_images_empty_alt():
    """Verifica el reemplazo de imagen cuando no hay texto alternativo."""
    text = "Imagen sin alt: ![](http://example.com/image.png)"
    result = MarkdownProcessor.clean_images(text)
    assert (
        "\n[Imagen: Sin descripción - http://example.com/image.png]\n"
        in result
    )


def test_clean_images_binary_content():
    """Verifica que se lance error al procesar contenido binario."""
    binary_data = "Algun texto \x00 binario aquí."
    with pytest.raises(InvalidMarkdownError) as exc_info:
        MarkdownProcessor.clean_images(binary_data)
    assert "caracteres binarios" in str(exc_info.value)


def test_clean_images_none_content():
    """Verifica el comportamiento cuando el contenido es nulo."""
    with pytest.raises(InvalidMarkdownError):
        MarkdownProcessor.clean_images(None)


def test_transform_trees_to_table():
    """Verifica que los bloques de tipo tree sean convertidos a tablas."""
    text = (
        "Texto previo\n"
        "```directory\n"
        "app/\n"
        "├── main.py                          ← Entrypoint FastAPI\n"
        "└── core/                            ← Config y middlewares\n"
        "```\n"
        "Texto posterior"
    )
    result = MarkdownProcessor.preprocess(text)
    assert "| Estructura de Directorios |" in result
    assert "| `app/` |  |" in result
    assert "| `├── main.py` | Entrypoint FastAPI |" in result
    assert "| `└── core/` | Config y middlewares |" in result

