# Diseño de Arquitectura y Decisiones Técnicas - Markdown to Docx Converter

Este documento describe la arquitectura, flujo de datos, decisiones técnicas y el diseño del manejo de errores orientado al usuario.

## 1. Arquitectura del Sistema

Se utilizará una arquitectura limpia estructurada en capas independientes:

```mermaid
graph TD
    Client[Cliente Web / Frontend HTML/CSS/JS] -->|Subida de .md y formato| Routers[Capa de Routers - FastAPI]
    Routers -->|Validación y Delegación| Services[Capa de Servicios - ConversionService]
    Services -->|Preprocesa Markdown| MarkdownParser[Filtro de Imágenes y Árboles]
    Services -->|Llamada al Sistema| PandocClient[Capa de Clientes - Pandoc wrapper]
    PandocClient -->|Genera .docx| PandocBin[Binario Pandoc]
    Services -->|Llamada al Sistema| LibreOfficeClient[Capa de Clientes - LibreOffice wrapper]
    LibreOfficeClient -->|Convierte .docx a .pdf| LOBin[Binario LibreOffice Headless]
```

### Componentes y Separación de Responsabilidades:
1. **Frontend (SPA):** Interfaz estática servida por FastAPI. Captura el archivo del usuario, permite seleccionar el formato (Word/PDF), maneja el estado de carga y descarga de forma inmediata.
2. **Capa de Routers (`app/routers/`):**
   * Recibe la petición HTTP POST en `/api/v1/convert` incluyendo el parámetro de formato de salida.
   * Valida la extensión, tamaño y delega. Expone un endpoint de estado `/api/v1/status` para reportar si LibreOffice está disponible.
3. **Capa de Servicios (`app/services/`):**
   * **`ConversionService`:** Contiene la lógica de negocio.
     1. Preprocesa el Markdown (imágenes y árboles de directorios).
     2. Llama al `PandocClient` para generar el `.docx` intermedio.
     3. Si se solicita PDF, llama al `LibreOfficeClient` pasándole el archivo `.docx` temporal para compilar a `.pdf`.
     4. Devuelve los bytes correspondientes.
     5. Limpia todos los archivos temporales generados.
4. **Capa de Clientes (`app/clients/`):**
   * **`PandocClient`:** Wrapper del binario `pandoc` para conversión fiel de Markdown a Word.
   * **`LibreOfficeClient`:** Wrapper del binario de LibreOffice (`soffice`) para ejecutar la conversión Headless de `.docx` a `.pdf`.

---

## 2. Decisiones Técnicas

| Concepto | Tecnología Elegida | Justificación |
| :--- | :--- | :--- |
| **Backend** | FastAPI | Ligero, rápido de implementar, auto-documentado y excelente soporte asíncrono para operaciones I/O. |
| **Gestor de Paquetes** | uv | Cumplimiento del estándar obligatorio. Extremadamente rápido y seguro. |
| **Conversor DOCX** | Pandoc (binario) | Herramienta de conversión universal. Respeta tablas complejas, listas y jerarquías. |
| **Conversor PDF** | LibreOffice Headless | Estándar libre multiplataforma que compila fielmente documentos de Office a PDF sin requerir un entorno MS Windows. |
| **Linter / Formatter** | Ruff | Cumplimiento de las directrices del proyecto para mantener el código formateado y libre de bugs comunes. |
| **Contenerización** | Docker + docker-compose | Permite empaquetar FastAPI, Pandoc y LibreOffice en una sola imagen reproducible localmente y en producción (VPS). |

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
