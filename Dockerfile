# Usar una imagen base de Python oficial y ligera
FROM python:3.11-slim

# Evitar que Python escriba archivos .pyc en disco y habilitar el buffer de salida
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Instalar Pandoc, LibreOffice (para PDF) y fuentes básicas
RUN apt-get update && apt-get install -y --no-install-recommends \
    pandoc \
    libreoffice \
    fonts-dejavu \
    && rm -rf /var/lib/apt/lists/*

# Copiar los binarios oficiales de uv para la gestión de dependencias
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# Establecer el directorio de trabajo dentro del contenedor
WORKDIR /app

# Copiar el archivo de configuración y el lockfile del proyecto
COPY pyproject.toml uv.lock /app/

# Sincronizar dependencias sin instalar dependencias de desarrollo
# Usamos link-mode=copy para asegurar compatibilidad en todo tipo de sistemas de archivos
RUN uv sync --frozen --no-dev --link-mode=copy

# Copiar el código fuente de la aplicación
COPY app /app/app

# Asegurar que los binarios instalados en el entorno virtual de uv estén en el PATH
ENV PATH="/app/.venv/bin:$PATH"

# Exponer el puerto por el que escuchará FastAPI
EXPOSE 8000

# Comando para levantar la aplicación
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
