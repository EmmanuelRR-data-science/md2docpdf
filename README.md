# Markdown to Word Converter

Aplicación web auto-alojada de nivel premium y ultra-ligera que permite cargar archivos Markdown (`.md`) y convertirlos de forma instantánea a documentos de Microsoft Word (`.docx`).

Esta aplicación se ejecuta en **Windows local** para pruebas rápidas y está **totalmente dockerizada** para un despliegue inmediato y seguro en producción bajo entornos Linux.

---

## 🚀 Características Principales
* **Preprocesamiento inteligente:** Detecta imágenes (`![alt](url)`) y las reemplaza por referencias de texto descriptivo `[Imagen: alt - url]` previniendo errores de recursos locales no encontrados o URLs rotas.
* **Conversión fiel:** Hace uso del motor universal de documentos **Pandoc** para garantizar que listas, tablas, títulos y estilos negrita/cursiva se exporten perfectamente.
* **Estilo estándar limpio:** Los documentos resultantes poseen el estilo corporativo por defecto de Word.
* **Manejo de Errores User-Centric:** Los tracebacks y fallos internos se quedan en los logs del servidor; el usuario recibe instrucciones claras, empáticas y accionables en lenguaje natural.
* **Interfaz Drag & Drop Moderna:** Área de arrastrar y soltar archivos interactiva con micro-animaciones, barra de progreso simulada y descarga automatizada.

---

## 🛠️ Stack Tecnológico
* **Backend:** Python 3.11+ / FastAPI
* **Conversión:** Pandoc
* **Gestión de dependencias:** uv
* **Calidad de código:** Ruff
* **Frontend:** HTML5 semántico y Vanilla CSS (Aesthetics Premium & Responsive)
* **Contenerización:** Docker / Docker Compose

---

## 💻 Ejecución Local (Windows)

### Requisitos Previos

1. **Instalar Pandoc:**
   * Descarga el instalador oficial de Windows en [pandoc.org/installing.html](https://pandoc.org/installing.html) o instálalo vía PowerShell:
     ```powershell
     winget install --id JohnMacFarlane.Pandoc
     ```
   * **Importante:** Asegúrate de que `pandoc` esté agregado al PATH del sistema (puedes verificarlo corriendo `pandoc --version` en una nueva terminal).

2. **Instalar uv:**
   * La herramienta de gestión ultra rápida de Python:
     ```powershell
     powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
     ```

### Pasos de Instalación y Arranque

1. Sincronizar las dependencias del proyecto (debido a las restricciones de OneDrive en enlaces duros, se recomienda forzar el modo de copia):
   ```powershell
   uv sync --extra dev --link-mode=copy
   ```

2. Ejecutar la suite de pruebas automatizadas para validar el correcto funcionamiento:
   ```powershell
   uv run pytest
   ```

3. Iniciar el servidor local en modo desarrollo:
   ```powershell
   uv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
   ```

4. Abre tu navegador en [http://127.0.0.1:8000](http://127.0.0.1:8000).

---

## 🐳 Ejecución en Producción (Dockerizada - Linux/Windows)

El entorno contenerizado ya incluye la instalación del binario de Pandoc de forma nativa e independiente del sistema anfitrión.

1. Construir y arrancar el contenedor:
   ```bash
   docker-compose up --build
   ```

2. Accede a la aplicación en [http://localhost:8000](http://localhost:8000).

---

## 📁 Estructura del Proyecto
```
app-md-word/
├── app/
│   ├── clients/
│   │   └── pandoc_client.py       # Interacción segura con el binario Pandoc
│   ├── core/
│   │   ├── config.py              # Configuraciones de entorno y logger
│   │   └── exceptions.py          # Excepciones y manejadores User-Centric
│   ├── routers/
│   │   └── conversion.py          # Endpoint /api/v1/convert y validaciones
│   ├── services/
│   │   ├── conversion_service.py  # Coordinación y ciclo de vida de archivos
│   │   └── markdown_processor.py  # Preprocesamiento y filtro de imágenes
│   ├── static/                    # Frontend HTML / Vanilla CSS / Vanilla JS
│   │   ├── app.js
│   │   ├── index.html
│   │   └── style.css
│   └── main.py                    # Punto de entrada FastAPI y middlewares
├── tests/                         # Pruebas unitarias y de integración (pytest)
│   ├── test_processor.py
│   └── test_router.py
├── Dockerfile                     # Imagen multi-etapa con Pandoc y uv
├── docker-compose.yml             # Orquestador Docker
├── pyproject.toml                 # Gestión de dependencias y reglas de Ruff
└── rfc.md                         # RFC de diseño arquitectónico
```
