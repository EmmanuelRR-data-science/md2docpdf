# Requerimientos del Sistema - Markdown to Docx Converter

Este documento detalla los requerimientos funcionales y no funcionales para la aplicación de conversión de Markdown a Word (.docx).

## 1. Requerimientos Funcionales (RF)

### RF-1: Interfaz de Usuario (UI/UX)
* **RF-1.1:** Interfaz web tipo Single Page Application (SPA) responsiva y moderna.
* **RF-1.2:** Zona de carga de archivos interactiva que soporte arrastrar y soltar (Drag & Drop) y selección de archivos clásica.
* **RF-1.3:** Validación en el cliente para permitir únicamente archivos con la extensión `.md`.
* **RF-1.4:** Animación o indicador de carga visualmente atractivo mientras el servidor procesa la conversión.
* **RF-1.5:** Botón para descargar el archivo `.docx` generado de forma inmediata tras completar el proceso.
* **RF-1.6:** Visualización de mensajes de error con lenguaje natural, claros y amigables.
* **RF-1.7:** Selector interactivo de formato (Word vs. PDF) y soporte de descarga dual en la pantalla de resultados si ambos motores están instalados.

### RF-2: Procesamiento y Conversión
* **RF-2.1:** Limpieza de imágenes en Markdown: El backend debe detectar referencias a imágenes en formato inline `![alt](url)` o de bloque, y reemplazarlas por un párrafo de texto descriptivo con el formato: `[Imagen: alt - url]`.
* **RF-2.2:** Conversión a `.docx`: Integrar Pandoc para realizar la conversión fiel del Markdown procesado a Word.
* **RF-2.3:** Preservación de formato: Asegurar el correcto mapeo de títulos (H1-H6), texto enriquecido (negrita, cursiva), listas (ordenadas y desordenadas), tablas y enlaces hipertexto.
* **RF-2.4:** Estilo estándar: El archivo resultante debe utilizar el estilo estándar y limpio predeterminado de Word.
* **RF-2.5:** Conversión a `.pdf`: Integrar LibreOffice en modo headless para compilar el documento `.docx` en un archivo PDF idéntico y optimizado.
* **RF-2.6:** Autodetección de capacidades: El servidor debe interrogar al sistema operativo para comprobar la presencia de LibreOffice. Si no está disponible, informará al cliente y desactivará el PDF de forma elegante (Degradación Graciosa).

### RF-3: Manejo de Errores User-Centric
* **RF-3.1:** Captura de excepciones en todas las capas del backend.
* **RF-3.2:** Sanitización de errores: Queda prohibido exponer tracebacks o códigos técnicos del sistema (como fallos de ejecución de Pandoc, LibreOffice o rutas locales) al cliente final.
* **RF-3.3:** Mensajes de usuario en lenguaje natural y accionables en español.
* **RF-3.4:** Registro técnico detallado (`logger.exception`) guardado únicamente en logs internos del servidor.

### RF-4: Autenticación e Historial de Usuarios
* **RF-4.1:** Autenticación con un solo clic mediante **Google OAuth2** (botón interactivo en el frontend).
* **RF-4.2:** Manejo de sesiones de usuario en el backend y frontend mediante tokens web JSON (**JWT**) seguros.
* **RF-4.3:** Persistencia del perfil del usuario (nombre, correo de Google, ID) e historial de conversiones ejecutadas.

---

## 2. Requerimientos No Funcionales (RNF)

## RNF-1: Plataforma y Entorno
* **RNF-1.1:** **Desarrollo Local:** Compatibilidad total para ejecutarse en Windows localmente.
* **RNF-1.2:** **Producción Dockerizada:** Contenerización de la app completa usando Docker, permitiendo su despliegue inmediato en entornos Linux (VPS).
* **RNF-1.3:** **Dependencia del Sistema:** Pandoc debe estar instalado y disponible en el Path del sistema o en la imagen Docker de producción.

## RNF-2: Stack Tecnológico y Estándares
* **RNF-2.1:** **Lenguaje:** Python 3.11+.
* **RNF-2.2:** **Framework Web:** FastAPI (para el backend) y Jinja2/HTML/CSS Vanilla (para el frontend).
* **RNF-2.3:** **Gestión de dependencias:** Gestionado exclusivamente con **uv** (`pyproject.toml`).
* **RNF-2.4:** **Calidad de Código:** Uso obligatorio de **Ruff** para linting y formateo.
* **RNF-2.5:** **Arquitectura:** Estructura limpia por capas (Routers, Servicios, Clientes).

## RNF-3: Seguridad
* **RNF-3.1:** Sanitización de nombres de archivo cargados para evitar ataques de inyección de rutas (Path Traversal).
* **RNF-3.2:** Almacenamiento temporal seguro de archivos procesados y eliminación periódica o tras su descarga.
* **RNF-3.3:** Secretos y Tokens: Ninguna credencial (como llaves de Google, llaves de JWT o contraseñas de BD) debe estar quemada en el código. Se usarán exclusivamente archivos `.env` protegidos en el servidor.

## RNF-4: Infraestructura de Datos
* **RNF-4.1:** **Motor de Base de Datos:** Persistencia utilizando **PostgreSQL**.
* **RNF-4.2:** **Aislamiento de Puertos:** El puerto de PostgreSQL no debe exponerse a internet. La comunicación con FastAPI se realizará únicamente a través de la red interna privada de Docker (Docker bridge).
