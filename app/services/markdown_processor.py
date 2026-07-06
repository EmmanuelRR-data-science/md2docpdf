import re

from app.core.exceptions import InvalidMarkdownError


class MarkdownProcessor:
    """Clase encargada de preprocesar el contenido del Markdown."""

    # Regex para capturar imágenes de Markdown estándar: ![alt](url "título opcional")
    IMAGE_PATTERN = re.compile(
        r'!\[([^\]]*?)\]\(([^)\s]+)(?:\s+["\'][^"\']*["\'])?\)'
    )

    # Regex para capturar bloques de código con árbol de directorios
    # Admite ```tree ... ``` o ```directory ... ```
    TREE_BLOCK_PATTERN = re.compile(
        r'```(?:tree|directory)\n(.*?)\n```',
        re.DOTALL
    )

    @classmethod
    def clean_images(cls, content: str) -> str:
        """Busca todas las referencias a imágenes y las reemplaza por anotaciones.

        Args:
            content: El texto Markdown original.

        Returns:
            El texto Markdown con imágenes limpiadas.

        Raises:
            InvalidMarkdownError: Si el contenido es inválido o binario.
        """
        if content is None:
            raise InvalidMarkdownError("El contenido del archivo es nulo.")

        if "\x00" in content:
            raise InvalidMarkdownError(
                "El archivo subido contiene caracteres binarios inválidos."
            )

        def replacement(match: re.Match) -> str:
            alt = match.group(1).strip()
            url = match.group(2).strip()

            if not alt:
                alt = "Sin descripción"

            return f"\n[Imagen: {alt} - {url}]\n"

        return cls.IMAGE_PATTERN.sub(replacement, content)

    @classmethod
    def transform_trees(cls, content: str) -> str:
        """Busca bloques de código 'tree' o 'directory' y los convierte en tablas.

        Esto garantiza una representación limpia y legible del árbol
        en Microsoft Word sin deformaciones.

        Args:
            content: El texto Markdown.

        Returns:
            El texto Markdown con los árboles transformados en tablas.
        """
        def tree_replacement(match: re.Match) -> str:
            block_content = match.group(1)
            lines = block_content.splitlines()
            table_lines = [
                "| Estructura de Directorios | Descripción |",
                "| :--- | :--- |"
            ]
            for line in lines:
                if not line.strip():
                    continue

                parts = []
                # Intentar separar por flechas o guiones comunes
                for separator in ["←", "<-", "<--", "—"]:
                    if separator in line:
                        parts = line.split(separator, 1)
                        break

                if not parts:
                    # Dividir por 3 o más espacios seguidos (alineación usual)
                    split_parts = re.split(r'\s{3,}', line, maxsplit=1)
                    if len(split_parts) == 2:
                        parts = split_parts

                if len(parts) == 2:
                    path = parts[0].rstrip()
                    desc = parts[1].strip()
                else:
                    path = line
                    desc = ""

                # Sanitizar el path para evitar backticks rotos y formatear monoespacio
                safe_path = path.replace("`", "")
                table_lines.append(f"| `{safe_path}` | {desc} |")

            return "\n" + "\n".join(table_lines) + "\n"

        return cls.TREE_BLOCK_PATTERN.sub(tree_replacement, content)

    @classmethod
    def preprocess(cls, content: str) -> str:
        """Aplica todas las etapas de preprocesamiento sobre el archivo Markdown.

        Args:
            content: Texto Markdown original.

        Returns:
            Texto Markdown preprocesado listo para Pandoc.
        """
        # Etapa 1: Limpiar imágenes
        cleaned = cls.clean_images(content)
        # Etapa 2: Transformar bloques de árbol de directorios a tablas
        return cls.transform_trees(cleaned)
