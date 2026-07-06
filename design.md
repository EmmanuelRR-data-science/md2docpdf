# Diseño de Arquitectura y Decisiones Técnicas - Markdown to Docx Converter

Este documento describe la arquitectura, flujo de datos, decisiones técnicas y el diseño del manejo de errores orientado al usuario.

## 1. Arquitectura del Sistema

Se utilizará una arquitectura limpia estructurada en capas independientes:

```mermaid
graph TD
    Client[Cliente Web / Frontend HTML/CSS/JS] -->|1. Carga .md / Login con Google| Routers[Capa de Routers - FastAPI]
    Routers -->|2. Delegación y Autenticación| Services[Capa de Servicios - AuthService / ConversionService]
    Services -->|3. Registro de Auditoría y Usuarios| DBClient[Capa de Clientes - Base de Datos Postgres]
    DBClient -->|SQLAlchemy/SQLModel| PostgreSQL[(Base de Datos PostgreSQL)]
    Services -->|4. Preprocesa Markdown| MarkdownParser[Filtro de Imágenes y Árboles]
    Services -->|5. Llamada al Sistema| PandocClient[Capa de Clientes - Pandoc wrapper]
    PandocClient -->|Genera .docx| PandocBin[Binario Pandoc]
    Services -->|6. Llamada al Sistema| LibreOfficeClient[Capa de Clientes - LibreOffice wrapper]
    LibreOfficeClient -->|Convierte a .pdf| LOBin[Binario LibreOffice Headless]
```

### Componentes y Separación de Responsabilidades:
1. **Frontend (SPA):** Interfaz estática servida por FastAPI. Captura el archivo del usuario, permite seleccionar el formato (Word/PDF), maneja el estado de carga y descarga, e integra el botón de inicio de sesión único (Google Sign-In).
2. **Capa de Routers (`app/routers/`):**
   * **`conversion.py`:** Recibe la petición HTTP POST en `/api/v1/convert` incluyendo el parámetro de formato de salida. Valida límites y delega.
   * **`auth.py`:** Maneja las rutas `/api/v1/auth/google`, `/api/v1/auth/callback` y `/api/v1/auth/me` para la gestión de usuarios y perfiles.
3. **Capa de Servicios (`app/services/`):**
   * **`ConversionService`:** Procesa Markdown, genera Word intermedio y PDF (si aplica), registrando los logs de consumo en base de datos.
   * **`AuthService`:** Valida tokens OAuth2 de Google, gestiona el flujo de sesión JWT y el alta/baja de usuarios.
4. **Capa de Clientes (`app/clients/`):**
   * **`PandocClient`:** Wrapper del binario de Pandoc.
   * **`LibreOfficeClient`:** Wrapper del binario de LibreOffice.
   * **`DatabaseClient`:** Conexiones y pool asíncrono para PostgreSQL usando SQLAlchemy.

---

## 2. Decisiones Técnicas

| Concepto | Tecnología Elegida | Justificación |
| :--- | :--- | :--- |
| **Backend** | FastAPI | Ligero, rápido de implementar y con excelente soporte asíncrono. |
| **Gestor de Paquetes** | uv | Cumplimiento del estándar obligatorio. Extremadamente rápido. |
| **Base de Datos** | PostgreSQL | Motor relacional robusto, estándar del proyecto y listo para producción. |
| **ORM / Acceso a Datos** | SQLAlchemy (Async) | Abstracción de base de datos asíncrona compatible con PostgreSQL. |
| **Autenticación** | Google OAuth2 + JWT | Minimiza la fricción de registro y asegura sesiones en cookies HttpOnly seguras. |
| **Conversor DOCX** | Pandoc (binario) | Conversor universal de Markdown a Word. |
| **Conversor PDF** | LibreOffice Headless | Compila fielmente documentos de Office a PDF. |
| **Linter / Formatter** | Ruff | Cumplimiento de las directrices del proyecto para formateo y calidad. |
| **Contenerización** | Docker + docker-compose | Empaqueta FastAPI, Pandoc, LibreOffice y la base de datos PostgreSQL de manera segura. |

---

## 3. Mapeo y Diseño del Manejo de Errores (User-Centric)

De acuerdo con el estándar del proyecto, queda estrictamente prohibido exponer tracebacks o errores internos de Pandoc al usuario. Se implementa la siguiente matriz de traducción de excepciones:

| Excepción Interna | Causa Técnica | Código HTTP | Mensaje Orientado al Usuario |
| :--- | :--- | :--- | :--- |
| `FileNotFoundError` (en Pandoc) | El binario de Pandoc no está instalado en el sistema local o contenedor. | `500` | "El motor de conversión no está disponible en este momento. Por favor, contacte al administrador del sistema." |
| `PDFConversionNotAvailableError` | LibreOffice no está instalado localmente en el host (degradación controlada). | `503` | "La conversión a PDF no está disponible en este entorno. Por favor, descargue el archivo en formato Word (.docx)." |
| `InvalidMarkdownError` | El archivo subido no es texto plano legible o es binario. | `400` | "El archivo cargado no parece ser un documento de texto válido (.md). Por favor, verifica el archivo e inténtalo de nuevo." |
| `PandocConversionError` | Pandoc falló al procesar el Markdown por un error sintáctico severo. | `422` | "No pudimos procesar la estructura del documento. Asegúrese de que el formato Markdown sea válido." |
| `PDFConversionError` | LibreOffice falló al compilar el docx intermedio a PDF. | `422` | "Ocurrió un error en el procesador al intentar generar el archivo PDF. Intente descargar el formato Word (.docx)." |
| `FileTooLargeError` | El archivo excede el tamaño máximo permitido (10 MB). | `413` | "El archivo es demasiado grande. El tamaño máximo permitido es de 10 MB." |
| Otras excepciones no controladas | Errores genéricos del servidor (I/O, memoria). | `500` | "Ocurrió un error inesperado al intentar convertir el documento. Por favor, inténtelo de nuevo más tarde." |

### Implementación del Log vs Mensaje
* **Logs Internos:** `logger.exception("Detalle técnico del error: ...")` para auditorías de desarrollo.
* **Respuesta API:** JSON formateado de forma amigable:
  ```json
  {
    "status": "error",
    "message": "Mensaje en lenguaje natural y accionable"
  }
  ```
