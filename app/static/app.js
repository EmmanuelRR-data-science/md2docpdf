document.addEventListener("DOMContentLoaded", () => {
    // --- Elementos de la UI ---
    const dropZone = document.getElementById("drop-zone");
    const fileInput = document.getElementById("file-input");
    const statusPanel = document.getElementById("status-panel");
    const fileNameEl = document.getElementById("file-name");
    const fileSizeEl = document.getElementById("file-size");
    const removeBtn = document.getElementById("remove-btn");
    const convertBtn = document.getElementById("convert-btn");
    
    const progressContainer = document.getElementById("progress-container");
    const progressBar = document.getElementById("progress-bar");
    const progressText = document.getElementById("progress-text");
    
    const resultPanel = document.getElementById("result-panel");
    const downloadDocxBtn = document.getElementById("download-docx-btn");
    const downloadPdfBtn = document.getElementById("download-pdf-btn");
    const resetBtn = document.getElementById("reset-btn");
    
    const errorPanel = document.getElementById("error-panel");
    const errorMessageEl = document.getElementById("error-message");
    const errorResetBtn = document.getElementById("error-reset-btn");

    // Elementos del selector de formato
    const formatOptionDocx = document.getElementById("option-docx");
    const formatOptionPdf = document.getElementById("option-pdf");
    const pdfUnavailableMsg = document.getElementById("pdf-unavailable-msg");
    const formatRadios = document.getElementsByName("output-format");

    // Elementos de Autenticación / SaaS
    const loginPromptCard = document.getElementById("login-prompt-card");
    const converterCard = document.getElementById("converter-card");
    const loginGoogleBtnNav = document.getElementById("login-google-btn-nav");
    const userInfoDisplay = document.getElementById("user-info-display");
    const userNameDisplay = document.getElementById("user-name-display");
    const userPlanBadge = document.getElementById("user-plan-badge");

    let selectedFile = null;
    let progressInterval = null;
    let pdfAvailable = false;

    // Guardar ObjectURLs creados para poder limpiarlos al resetear
    let generatedUrls = {
        docx: null,
        pdf: null
    };

    // --- 0. Verificar el estado de autenticación ---
    fetch("/api/v1/auth/me")
        .then(response => response.json())
        .then(data => {
            if (data && data.logged_in) {
                // El usuario está logueado -> Mostrar zona de conversión
                loginPromptCard.classList.add("hidden");
                converterCard.classList.remove("hidden");
                loginGoogleBtnNav.classList.add("hidden");
                userInfoDisplay.classList.remove("hidden");
                
                // Mostrar datos del usuario
                userNameDisplay.textContent = data.name || data.email;
                userPlanBadge.textContent = data.plan_type || "free";
                userPlanBadge.className = `user-plan-badge plan-${(data.plan_type || "free").toLowerCase()}`;

                // Cargar soporte de conversión PDF
                checkConversionStatus();
            } else {
                // El usuario es anónimo -> Mostrar prompt de login
                loginPromptCard.classList.remove("hidden");
                converterCard.classList.add("hidden");
                loginGoogleBtnNav.classList.remove("hidden");
                userInfoDisplay.classList.add("hidden");
            }
        })
        .catch(err => {
            console.error("Error al validar sesión del usuario:", err);
            loginPromptCard.classList.remove("hidden");
            converterCard.classList.add("hidden");
        });

    function checkConversionStatus() {
        // --- 1. Consultar estado del servidor al cargar la página ---
        fetch("/api/v1/status")
            .then(response => response.json())
            .then(data => {
                if (data && data.pdf_available) {
                    pdfAvailable = true;
                    formatOptionPdf.classList.remove("disabled");
                    pdfUnavailableMsg.classList.add("hidden");
                    const radioPdf = document.querySelector('input[name="output-format"][value="pdf"]');
                    if (radioPdf) radioPdf.disabled = false;
                } else {
                    pdfAvailable = false;
                    formatOptionPdf.classList.add("disabled");
                    pdfUnavailableMsg.classList.remove("hidden");
                    const radioPdf = document.querySelector('input[name="output-format"][value="pdf"]');
                    if (radioPdf) radioPdf.disabled = true;
                }
            })
            .catch(err => {
                console.error("No se pudo obtener el estado de soporte PDF:", err);
                pdfAvailable = false;
                formatOptionPdf.classList.add("disabled");
                pdfUnavailableMsg.classList.remove("hidden");
            });
    };

    // --- 2. Lógica interactiva del selector de formatos ---
    [formatOptionDocx, formatOptionPdf].forEach(optionEl => {
        optionEl.addEventListener("click", () => {
            if (optionEl.classList.contains("disabled")) return;

            // Quitar clase activa
            formatOptionDocx.classList.remove("active");
            formatOptionPdf.classList.remove("active");

            // Agregar clase activa
            optionEl.classList.add("active");

            // Marcar el radio input correspondiente
            const radioInput = optionEl.querySelector('input[type="radio"]');
            if (radioInput) {
                radioInput.checked = true;
            }
        });
    });

    // --- Drag & Drop Handlers ---
    ["dragenter", "dragover"].forEach(eventName => {
        dropZone.addEventListener(eventName, (e) => {
            e.preventDefault();
            e.stopPropagation();
            dropZone.classList.add("dragover");
        }, false);
    });

    ["dragleave", "drop"].forEach(eventName => {
        dropZone.addEventListener(eventName, (e) => {
            e.preventDefault();
            e.stopPropagation();
            dropZone.classList.remove("dragover");
        }, false);
    });

    dropZone.addEventListener("drop", (e) => {
        const dt = e.dataTransfer;
        const files = dt.files;
        if (files.length > 0) {
            handleFileSelection(files[0]);
        }
    });

    dropZone.addEventListener("click", (e) => {
        if (e.target.closest(".select-btn") || e.target === fileInput) {
            return;
        }
        fileInput.click();
    });

    fileInput.addEventListener("change", (e) => {
        if (e.target.files.length > 0) {
            handleFileSelection(e.target.files[0]);
        }
    });

    // --- Procesamiento de Archivo Seleccionado ---
    function handleFileSelection(file) {
        if (!file.name.toLowerCase().endsWith(".md")) {
            showError("El archivo seleccionado debe ser un documento en formato Markdown (.md).");
            return;
        }

        selectedFile = file;
        fileNameEl.textContent = file.name;
        fileSizeEl.textContent = formatBytes(file.size);

        dropZone.classList.add("hidden");
        errorPanel.classList.add("hidden");
        resultPanel.classList.add("hidden");
        statusPanel.classList.remove("hidden");
        
        convertBtn.classList.remove("hidden");
        progressContainer.classList.add("hidden");
        progressBar.style.width = "0%";
    }

    removeBtn.addEventListener("click", (e) => {
        e.stopPropagation();
        resetToInitial();
    });

    // --- Envío de Solicitud de Conversión ---
    convertBtn.addEventListener("click", () => {
        if (!selectedFile) return;

        // Leer formato seleccionado
        let selectedFormat = "docx";
        const activeRadio = document.querySelector('input[name="output-format"]:checked');
        if (activeRadio) {
            selectedFormat = activeRadio.value;
        }

        // Iniciar estados visuales de carga
        convertBtn.classList.add("hidden");
        progressContainer.classList.remove("hidden");
        animateProgressBar(selectedFormat);

        const formData = new FormData();
        formData.append("file", selectedFile);

        fetch(`/api/v1/convert?format=${selectedFormat}`, {
            method: "POST",
            body: formData
        })
        .then(async response => {
            clearInterval(progressInterval);
            
            if (response.ok) {
                let filename = selectedFile.name.replace(/\.md$/i, `.${selectedFormat}`);
                const disposition = response.headers.get("Content-Disposition");
                if (disposition && disposition.indexOf("filename=") !== -1) {
                    const filenameRegex = /filename[^;=\n]*=((['"]).*?\2|[^;\n]*)/;
                    const matches = filenameRegex.exec(disposition);
                    if (matches != null && matches[1]) {
                        filename = matches[1].replace(/['"]/g, "");
                    }
                }

                const blob = await response.blob();
                handleSuccess(blob, filename, selectedFormat);
            } else {
                let message = "Ocurrió un error inesperado al intentar convertir el documento.";
                try {
                    const errData = await response.json();
                    if (errData && errData.message) {
                        message = errData.message;
                    }
                } catch {
                    // Ignorar error al parsear JSON
                }
                showError(message);
            }
        })
        .catch(err => {
            clearInterval(progressInterval);
            console.error("Error en petición fetch:", err);
            showError("No se pudo conectar con el servidor. Verifica tu conexión local o Docker.");
        });
    });

    // --- Conversión On-Demand para Descarga Dual ---
    async function convertOnDemand(format, buttonEl, originalText) {
        if (!selectedFile) return;

        buttonEl.textContent = "Generando archivo...";
        buttonEl.style.pointerEvents = "none";
        buttonEl.style.opacity = "0.7";

        const formData = new FormData();
        formData.append("file", selectedFile);

        try {
            const response = await fetch(`/api/v1/convert?format=${format}`, {
                method: "POST",
                body: formData
            });

            if (response.ok) {
                let filename = selectedFile.name.replace(/\.md$/i, `.${format}`);
                const disposition = response.headers.get("Content-Disposition");
                if (disposition && disposition.indexOf("filename=") !== -1) {
                    const filenameRegex = /filename[^;=\n]*=((['"]).*?\2|[^;\n]*)/;
                    const matches = filenameRegex.exec(disposition);
                    if (matches != null && matches[1]) {
                        filename = matches[1].replace(/['"]/g, "");
                    }
                }

                const blob = await response.blob();
                const fileURL = URL.createObjectURL(blob);
                
                // Guardar la URL en memoria y configurar el botón
                generatedUrls[format] = fileURL;
                buttonEl.href = fileURL;
                buttonEl.download = filename;

                // Lanzar la descarga
                const tempLink = document.createElement("a");
                tempLink.href = fileURL;
                tempLink.download = filename;
                tempLink.click();
            } else {
                let message = "No se pudo compilar este formato secundario.";
                try {
                    const errData = await response.json();
                    if (errData && errData.message) {
                        message = errData.message;
                    }
                } catch {
                    // Ignorar
                }
                alert(message);
            }
        } catch (err) {
            console.error("Error en descarga dual:", err);
            alert("No se pudo conectar con el servidor para la conversión adicional.");
        } finally {
            buttonEl.textContent = originalText;
            buttonEl.style.pointerEvents = "auto";
            buttonEl.style.opacity = "1";
        }
    }

    // Registrar los click listeners para descargas bajo demanda
    downloadDocxBtn.addEventListener("click", (e) => {
        if (downloadDocxBtn.getAttribute("href") === "#") {
            e.preventDefault();
            convertOnDemand("docx", downloadDocxBtn, "Descargar en Word (.docx)");
        }
    });

    downloadPdfBtn.addEventListener("click", (e) => {
        if (downloadPdfBtn.getAttribute("href") === "#") {
            e.preventDefault();
            convertOnDemand("pdf", downloadPdfBtn, "Descargar en PDF (.pdf)");
        }
    });

    // --- Manejo de Éxito ---
    function handleSuccess(blob, filename, format) {
        const fileURL = URL.createObjectURL(blob);
        generatedUrls[format] = fileURL;

        // Resetear ambos botones
        downloadDocxBtn.href = "#";
        downloadDocxBtn.removeAttribute("download");
        downloadPdfBtn.href = "#";
        downloadPdfBtn.removeAttribute("download");

        // Asignar el enlace del archivo que acabamos de descargar
        if (format === "docx") {
            downloadDocxBtn.href = fileURL;
            downloadDocxBtn.download = filename;
        } else {
            downloadPdfBtn.href = fileURL;
            downloadPdfBtn.download = filename;
        }

        // Mostrar / ocultar el botón PDF según la disponibilidad general
        if (pdfAvailable) {
            downloadPdfBtn.classList.remove("hidden");
        } else {
            downloadPdfBtn.classList.add("hidden");
        }

        statusPanel.classList.add("hidden");
        resultPanel.classList.remove("hidden");

        // Lanzar descarga inmediata automáticamente
        const autoLink = document.createElement("a");
        autoLink.href = fileURL;
        autoLink.download = filename;
        autoLink.click();
    }

    // --- Manejo de Errores ---
    function showError(message) {
        errorMessageEl.textContent = message;
        statusPanel.classList.add("hidden");
        dropZone.classList.add("hidden");
        errorPanel.classList.remove("hidden");
    }

    // --- Utilidades ---
    function resetToInitial() {
        selectedFile = null;
        fileInput.value = "";
        clearInterval(progressInterval);

        // Revocar URLs generadas para evitar fugas de memoria en el navegador
        Object.keys(generatedUrls).forEach(key => {
            if (generatedUrls[key]) {
                URL.revokeObjectURL(generatedUrls[key]);
                generatedUrls[key] = null;
            }
        });

        statusPanel.classList.add("hidden");
        resultPanel.classList.add("hidden");
        errorPanel.classList.add("hidden");
        dropZone.classList.remove("hidden");
    }

    resetBtn.addEventListener("click", resetToInitial);
    errorResetBtn.addEventListener("click", resetToInitial);

    function formatBytes(bytes, decimals = 2) {
        if (bytes === 0) return "0 Bytes";
        const k = 1024;
        const dm = decimals < 0 ? 0 : decimals;
        const sizes = ["Bytes", "KB", "MB", "GB"];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(dm)) + " " + sizes[i];
    }

    function animateProgressBar(format) {
        progressBar.style.width = "0%";
        progressText.textContent = "Procesando documento...";

        let currentPercent = 0;
        progressInterval = setInterval(() => {
            if (currentPercent < 35) {
                currentPercent += 10;
                progressText.textContent = "Analizando estructura del documento...";
            } else if (currentPercent < 60) {
                currentPercent += 4;
                progressText.textContent = "Compilando con el motor Pandoc...";
            } else if (currentPercent < 85) {
                currentPercent += 2;
                if (format === "pdf") {
                    progressText.textContent = "Ejecutando motor LibreOffice Headless (PDF)...";
                } else {
                    progressText.textContent = "Finalizando empaquetado Word (.docx)...";
                }
            } else if (currentPercent < 95) {
                currentPercent += 0.5;
                progressText.textContent = "Guardando documento...";
            }
            
            progressBar.style.width = `${currentPercent}%`;
        }, 150);
    }
});
