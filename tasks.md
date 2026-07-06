# Plan de Tareas de Implementación - Markdown to Docx Converter

Este documento sirve como la lista de control de desarrollo (checklist) que guiará la ejecución del proyecto paso a paso de forma ordenada.

## Fase 1: Inicialización del Proyecto y Configuración del Entorno
- [ ] **Tarea 1.1:** Inicializar la estructura de directorios del backend y frontend (`app/`, `app/routers`, `app/services`, `app/clients`, `app/core`, `app/static`, `tests/`).
- [ ] **Tarea 1.2:** Crear y configurar `pyproject.toml` usando **uv** declarando dependencias (`fastapi`, `uvicorn`, `pypandoc`, `pydantic`, `pytest`, `ruff`, `python-multipart`).
- [ ] **Tarea 1.3:** Configurar las herramientas de calidad de código **Ruff** (reglas de formateo y linting).
- [ ] **Tarea 1.4:** Crear la configuración global de entorno en `app/core/config.py` y el logger central.

## Fase 2: Implementación de la Capa de Clientes
- [ ] **Tarea 2.1:** Crear `app/clients/pandoc_client.py` con una clase `PandocClient` que verifique la existencia de Pandoc en el sistema al arrancar.
- [ ] **Tarea 2.2:** Implementar el método de conversión en `PandocClient` que ejecute el binario de forma segura y maneje los errores internos del sistema (ej: comando no encontrado o fallo del proceso), arrojando excepciones personalizadas legibles.

## Fase 3: Implementación de la Capa de Servicios
- [ ] **Tarea 3.1:** Crear excepciones personalizadas de negocio en `app/core/exceptions.py` (ej. `PandocNotInstalledError`, `InvalidMarkdownError`, etc.).
- [ ] **Tarea 3.2:** Implementar la lógica de preprocesamiento de Markdown para extraer imágenes en `app/services/markdown_processor.py`. Debe usar expresiones regulares para capturar `![alt](url)` y reemplazarlos por `[Imagen: alt - url]`.
- [ ] **Tarea 3.3:** Crear `app/services/conversion_service.py` que:
  * Integre el preprocesador de Markdown.
  * Cree archivos temporales para el Markdown modificado y el `.docx` de salida de manera segura.
  * Invoque al `PandocClient`.
  * Devuelva los bytes del archivo `.docx` y garantice la limpieza absoluta de los archivos temporales (mediante bloques `try...finally`).

## Fase 4: Implementación de la Capa de Routers e Integración
- [ ] **Tarea 4.1:** Crear los enrutadores en `app/routers/conversion_router.py` con un endpoint `/api/v1/convert` que valide el tipo de archivo (extensión `.md` y tamaño máximo).
- [ ] **Tarea 4.2:** Configurar el manejador global de excepciones en FastAPI para interceptar las excepciones personalizadas y convertirlas en respuestas JSON de error orientadas al usuario final (sin tracebacks).
- [ ] **Tarea 4.3:** Crear el archivo principal `app/main.py` para levantar la aplicación FastAPI, montar los archivos estáticos de la UI y los enrutadores.

## Fase 5: Desarrollo de la Interfaz de Usuario (Frontend)
- [ ] **Tarea 5.1:** Crear `app/static/index.html` con estructura HTML5 semántica y SEO básico.
- [ ] **Tarea 5.2:** Crear `app/static/style.css` con estilos Vanilla CSS modernos, paleta de colores HSL curada, bordes suaves, sombras y animaciones interactivas para arrastrar y soltar.
- [ ] **Tarea 5.3:** Implementar `app/static/app.js` para controlar el flujo de subida de archivos vía AJAX (Fetch API), manejar el estado visual de carga y descargar el archivo final de forma transparente.

## Fase 6: Pruebas Unitarias e Integración
- [ ] **Tarea 6.1:** Crear tests para el preprocesamiento de imágenes en Markdown (`tests/test_processor.py`).
- [ ] **Tarea 6.2:** Crear tests de integración para el endpoint de conversión y el middleware de excepciones (`tests/test_router.py`).

## Fase 7: Dockerización y Empaquetado
- [ ] **Tarea 7.1:** Crear `Dockerfile` instalando Python, Pandoc (`apt-get install -y pandoc`), y las dependencias vía **uv**.
- [ ] **Tarea 7.2:** Crear `docker-compose.yml` para levantar la aplicación de manera local con un comando simple.
- [ ] **Tarea 7.3:** Escribir el `README.md` con instrucciones de cómo instalar y ejecutar tanto localmente en Windows (instalando Pandoc manualmente) como con Docker.

## Fase 8: Integración de Conversión a PDF y Descarga Dual
- [ ] **Tarea 8.1:** Crear `app/clients/libreoffice_client.py` con autodetección de binarios (`soffice` / `libreoffice`) en Windows y Linux.
- [ ] **Tarea 8.2:** Implementar la lógica de conversión DOCX a PDF en el cliente y su orquestación en el `ConversionService`.
- [ ] **Tarea 8.3:** Agregar excepciones de PDF en `app/core/exceptions.py` y actualizar el endpoint `/api/v1/convert` para soportar el formato. Crear un nuevo endpoint de status `/api/v1/status` que informe sobre la disponibilidad del convertidor PDF.
- [ ] **Tarea 8.4:** Modificar el Frontend (HTML, CSS y JS) para permitir seleccionar el formato, verificar la salud del servidor al cargar la página (habilitando/deshabilitando la opción de PDF) y dar soporte a la pantalla de resultados con descarga dual.
- [ ] **Tarea 8.5:** Actualizar el `Dockerfile` para instalar `libreoffice` en la imagen de producción y realizar pruebas generales de integración.

## Fase 9: Autenticación de Google y Base de Datos PostgreSQL
- [ ] **Tarea 9.1:** Configurar la base de datos PostgreSQL en `docker-compose.yml` usando una red bridge interna segura y mapear volúmenes persistentes.
- [ ] **Tarea 9.2:** Crear un archivo de configuración `.env.example` y documentar las variables de entorno de Google OAuth2 y claves secretas JWT.
- [ ] **Tarea 9.3:** Implementar la conexión de base de datos asíncrona usando SQLAlchemy y declarar los modelos de datos para Usuarios, Suscripciones e Historial de conversiones.
- [ ] **Tarea 9.4:** Implementar el servicio `AuthService` para verificar los tokens JWT de Google y emitir tokens JWT propios.
- [ ] **Tarea 9.5:** Crear el router de autenticación (`app/routers/auth.py`) con endpoints `/auth/google`, `/auth/callback` y `/auth/me`.
- [ ] **Tarea 9.6:** Modificar el frontend (`index.html`, `style.css`, `app.js`) para integrar el botón "Iniciar Sesión con Google", manejar la sesión y visualizar el historial del usuario.
- [ ] **Tarea 9.7:** Desplegar los servicios actualizados en el VPS e integrar migraciones iniciales de base de datos.
