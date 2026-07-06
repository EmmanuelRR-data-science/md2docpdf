# RFC - Markdown to Word Converter

* **Author(s):** Antigravity AI
* **Status:** Propuesta
* **Última actualización:** 2026-07-06
* **Repositorio:** `c:\Users\EmmanuelRamírez\OneDrive - PhiQus\Escritorio\app-md-word`

---

## 1. Goals (Objetivos)
* Proporcionar un conversor web local y dockerizado rápido para transformar archivos en formato Markdown (`.md`) a formato Microsoft Word (`.docx`).
* Respetar con precisión el formato de texto y estructuras del Markdown (títulos, negritas, listas, tablas, enlaces).
* Seguir las directrices de desarrollo limpio especificadas en el proyecto (arquitectura por capas, gestión con `uv`, calidad de código Ruff).
* Implementar un manejo de errores centrado en el usuario (User-Centric) que traduzca cualquier fallo técnico a instrucciones sencillas y comprensibles en español.

## 2. Non-Goals (No Objetivos)
* Soporte para otros formatos de entrada (como HTML, LaTeX o PDF) en esta versión inicial.
* Conversión de imágenes o almacenamiento persistente de imágenes locales. Las imágenes se sustituirán por texto indicativo para cumplir el requerimiento del usuario y mantener el diseño simple y desacoplado de dependencias complejas de procesamiento de gráficos.
* Autenticación de usuarios o sistema de base de datos multi-inquilino. La app está pensada para ser de uso privado o en red interna.

## 3. Background (Contexto)
La redacción de documentos en Markdown es sumamente eficiente y popular en el ámbito de desarrollo de software y ciencia de datos. Sin embargo, para la entrega formal en entornos corporativos, Microsoft Word (`.docx`) sigue siendo el estándar dominante.
Para solucionar esta brecha sin depender de servicios en la nube de terceros que puedan comprometer la privacidad de los datos, desarrollaremos esta solución self-hosted basada en Pandoc y FastAPI.

## 4. Overview (Descripción General)
La aplicación constará de:
1. **Frontend:** Una SPA moderna construida con HTML5 y Vanilla CSS que permite arrastrar un archivo `.md`, solicitar la conversión y descargar el `.docx`.
2. **Backend:** Un servidor FastAPI en Python 3.11+. Este backend preprocesará el texto del Markdown cargado para sustituir la sintaxis de imágenes, lo pasará a Pandoc a través de la CLI del sistema, y responderá con el documento `.docx` en forma de flujo binario directo.
3. **Contenerización:** Un contenedor de Docker que instalará `pandoc` a nivel del sistema operativo Debian/Alpine y empaquetará el backend de Python para garantizar portabilidad e independencia de plataforma.

## 5. Detailed Design (Diseño Detallado)

### 5.1 Preprocesamiento de Markdown
Antes de enviar el Markdown a Pandoc, el servicio aplicará un filtro de expresiones regulares para reemplazar las imágenes:
* Expresión regular: `!\[(.*?)\]\((.*?)\)`
* Reemplazo: `\n[Imagen: \1 - \2]\n`

Esto removerá las imágenes del procesamiento de Pandoc evitando errores de archivos locales faltantes o descargas rotas de URLs, dejando una anotación limpia en el documento final.

### 5.2 Conversión con Pandoc
El backend llamará al binario de Pandoc mediante `subprocess.run()`. El comando general ejecutado tras bambalinas será:
```bash
pandoc archivo_procesado.md -o archivo_salida.docx
```
Ambos archivos se crearán en el directorio temporal del sistema de forma segura usando la librería `tempfile` de Python para evitar colisiones de concurrencia.

### 5.3 Conversión a PDF con LibreOffice
Si el usuario solicita descarga en formato PDF, el servicio encadenará una segunda etapa de conversión llamando a LibreOffice en modo Headless (`soffice`):
```bash
soffice --headless --convert-to pdf --outdir [directorio_temporal] archivo_salida.docx
```
Esto generará un archivo `.pdf` en el mismo directorio temporal. Para maximizar la portabilidad local en Windows, el backend detectará si LibreOffice está en el PATH y permitirá la degradación graciosa de la característica, reportándolo a la UI.

### 5.4 Control de Flujo y Gestión de Archivos Temporales
El servicio implementará un bloque `try...finally` estricto:
1. Crear Markdown temporal y escribir el texto preprocesado.
2. Definir ruta del `.docx` temporal.
3. Ejecutar Pandoc para generar el `.docx`.
4. Si se requiere PDF, definir ruta del `.pdf` y ejecutar LibreOffice.
5. Cargar los bytes del archivo final (docx o pdf) en memoria.
6. Eliminar todos los archivos temporales de forma inmediata en el bloque `finally`.
7. Enviar los bytes correspondientes en un `Response` de FastAPI.

### 5.5 Flujo de Autenticación con Google y JWT
1. El frontend inicia el diálogo OAuth2 de Google.
2. Al recibir el callback de Google con el token, el servicio `AuthService` lo valida en el backend contra las APIs oficiales de Google.
3. Se verifica si el usuario existe en PostgreSQL. Si no, se crea un nuevo perfil de usuario.
4. El backend emite un token de sesión JWT firmado y seguro, almacenado en las cabeceras HTTP del cliente para subsecuentes peticiones autorizadas.

---

## 6. Consideraciones y Métricas

### 6.1 Consideraciones de Seguridad
* **Inyección de Comandos (OS Injection):** Se utilizará el paso seguro de parámetros en `subprocess.run` pasando argumentos como lista y desactivando `shell=True` para evitar cualquier inyección a través de nombres de archivos o contenido, tanto en Pandoc como en LibreOffice.
* **Sanitización:** Los nombres de archivo subidos se renombrarán a identificadores UUID seguros para evitar ataques de *Path Traversal* (`../`).
* **Aislamiento de la Base de Datos:** De acuerdo con las políticas corporativas del VPS, el contenedor de **PostgreSQL** no expondrá su puerto `5432` a internet. Estará estrictamente confinado dentro de una red bridge privada de Docker, de modo que solo la API de FastAPI pueda comunicarse con él.
* **Almacenamiento Seguro de Secretos:** Toda la información confidencial (credenciales de Google Cloud, clave secreta JWT, contraseñas de BD) se gestionará a través de variables de entorno mediante un archivo `.env` excluido del control de versiones.

### 6.2 Métricas de Éxito
* **Tasa de Conversión Exitosa:** Porcentaje de conversiones exitosas sobre el total de intentos (>99% para Markdown estándar).
* **Tiempo de Respuesta:** Tiempo transcurrido para la conversión de archivos de hasta 5MB (< 2 segundos para DOCX, < 5 segundos para PDF).
* **Fidelidad de Autenticación:** Tasa de inicio de sesión exitoso por encima del 99.9%.
* **Ausencia de Fugas de Disco:** Verificación de que no queden archivos huérfanos en la carpeta temporal tras las ejecuciones.

---

## 7. Links y Referencias
* [Requirements Document](file:///c:/Users/EmmanuelRam%C3%ADrez/OneDrive%20-%20PhiQus/Escritorio/app-md-word/requirements.md)
* [Design Document](file:///c:/Users/EmmanuelRam%C3%ADrez/OneDrive%20-%20PhiQus/Escritorio/app-md-word/design.md)
* [Tasks Document](file:///c:/Users/EmmanuelRam%C3%ADrez/OneDrive%20-%20PhiQus/Escritorio/app-md-word/tasks.md)
* [FastAPI Documentation](https://fastapi.tiangolo.com)
* [Pandoc Official Manual](https://pandoc.org/MANUAL.html)
