# Magic AI 2.0

Prototipo local para estudiar y enseñar decisiones de **Pauper Monored Rally con
Inventor's Axe**. Combina una biblioteca revisada por humanos con modelos locales.
Su objetivo futuro es un agente competitivo; la versión actual todavía no juega
partidas ni demuestra mejora competitiva.

## Arquitectura

| Componente | Código | Responsabilidad |
|---|---|---|
| API local | magic2/app.py | FastAPI, importación, consultas y revisión |
| Conocimiento | magic2/store.py | SQLite, versiones, fuentes, revisión y recuperación |
| Multimedia | magic2/media.py | Inspección, FFmpeg, transcripción y fotogramas |
| Modelos | magic2/llm.py | Ollama local y validación de respuestas estructuradas |
| Interfaz | static/ | HTML, CSS y JavaScript sin build frontend |
| Pruebas | tests/ | Persistencia, temporalidad, fuentes, legalidad de IDs y API |

El servidor usa **127.0.0.1:8770** y el runtime Ollama aislado **127.0.0.1:11435**.
No hay despliegue web, exposición a Internet ni APIs pagas.
El esquema está en [docs/schema.sql](docs/schema.sql); el código lo crea al iniciar.
No existe todavía un sistema de migraciones versionadas.

## Preparación en Windows

Requisitos: Windows, Python **3.12 de 64 bits**, Git y PowerShell.
GPU NVIDIA recomendada para los LLM. El entorno probado tiene RTX 5070 de 12 GB.
Se necesita Internet para instalar dependencias y descargar modelos; luego el
procesamiento habitual funciona localmente. Reservar aproximadamente 20 GB libres.

Después de clonar este repositorio privado, abrir PowerShell en su carpeta:

    .\Setup.ps1 -DownloadOllama -DownloadModels

Si el equipo no tiene el launcher py, indicar el ejecutable Python:

    .\Setup.ps1 -PythonExecutable 'C:\ruta\python.exe' -DownloadOllama -DownloadModels

Si PowerShell bloquea scripts locales, puede ejecutarse sólo esta invocación con:

    powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\Setup.ps1 -DownloadOllama -DownloadModels

Setup crea un entorno aislado, instala requirements.lock.txt, prepara directorios,
descarga Ollama portable 0.40.6 oficial y los modelos. No instala servicios de Windows.
Los modelos no están incluidos en Git. Sin los switches de descarga sólo prepara Python.
La descarga de modelos inicia los servicios locales; Detener.cmd los cierra.

### Ollama y Qwen3 8B

Modelo inicial para enseñanza: **qwen3:8b**, Q4_K_M.
Modelo visual: **qwen3.5:4b**, Q4_K_M.
Qwen3.5 9B está registrado como candidato, pero no instalado ni validado.

Los scripts usan tools/ollama/ollama.exe y models/ollama, sin depender del Ollama
global del usuario. Para volver a descargar un modelo con el servidor iniciado:

    $env:OLLAMA_HOST='127.0.0.1:11435'
    .\tools\ollama\ollama.exe pull qwen3:8b

Para preparar Whisper por separado:

    .\.venv\Scripts\python.exe scripts\prepare_local.py --whisper

La configuración efectiva está en Start.ps1 y magic2/llm.py.
.env.example documenta variables; **la aplicación no carga archivos .env**.
No se necesita ninguna clave API.

## Iniciar y detener

- Doble clic en **Iniciar.cmd**: abre http://127.0.0.1:8770.
- **Detener.cmd**: detiene los servicios propios y sus procesos hijos.
- Para iniciar sin abrir navegador: .\Start.ps1 -NoBrowser.

Cerrar la pestaña no detiene el servidor. No cambiar los hosts a 0.0.0.0.
Ollama libera modelos inactivos; los pesos permanecen en disco.

## Interfaz y enseñanza

**Estudiar videos:** fuentes, archivos autorizados, transcripción, línea temporal,
fotogramas y enseñanzas. Abrir Revisar enseñanza para corregir estado previo,
incertidumbre, interpretación y evidencia. Indicar revisor y elegir Aprobada,
Rechazada o Retirada. Las revisiones persisten y conservan historial.

**Enseñar:** describir una posición y consultar un modelo. Se pueden aportar
alternativas en formato identificador | descripción. Estos IDs aún no equivalen
a acciones validadas por XMage. La respuesta incluye fuentes e incertidumbre.
Guardar una corrección conserva su vínculo con la decisión; también se pueden
crear enseñanzas independientes.

**Consultar estado previo guardado:** disponible desde el editor tras guardar y
aprobar el estado. Excluye la acción que ocurrió, explicación, resultado y lecciones
de toda la misma familia de fuentes. Los cambios sin guardar no se envían.

**Jugar:** pendiente de integrar. **Progreso:** recuentos reales y modelos instalados;
cero actualizaciones de parámetros. No es una medición de habilidad competitiva.

## Biblioteca y protección de evaluación

Cada enseñanza conserva fuente, versión de mazo, posición, información desconocida,
acción, alternativas, interpretación, corrección, revisor y estado.
La recuperación es léxica, no semántica: sólo aprobadas, aplicables a nuestra lista
y pertenecientes a estudio/train. Las correcciones heredan la familia y partición
de su material original. Validation y test no entran en la memoria recuperada.

Los puntos organizan ejemplos; **no se convierten en recompensas RL**.
Guardar una enseñanza cambia la memoria, no los pesos del modelo.
Texto libre requiere revisión humana para evitar información futura.

## Importar videos autorizados

1. En Estudiar videos, elegir un archivo propio o autorizado y confirmar el permiso.
2. Dar título, partición y referencia opcional. Límite: 4 GB y 4 horas.
3. Abrir material y seleccionar Transcribir localmente.
4. Revisar comentarios candidatos, elegir un tiempo y consultar el fotograma.
5. Corregir y aprobar enseñanzas sólo cuando la evidencia lo permita.

Whisper base usa CPU INT8 y cuatro hilos. Pausa/cancelación se aplican entre segmentos.
El VLM produce candidatos, no una reconstrucción autoritativa del juego.
También se admite transcripción JSON con start, end y text.
Los enlaces YouTube se guardan como referencias: **no hay descargador de YouTube**.

## Ejecutar tests

Instalar las dependencias de desarrollo y Chromium una vez:

    .\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
    .\.venv\Scripts\python.exe -m playwright install chromium


    .\.venv\Scripts\python.exe -m pytest -q

Los tests automatizados no necesitan pesos LLM ni conexión de inferencia.
Si Node está instalado, comprobar el frontend con:

    node --check static\app.js

Diagnóstico opcional con modelos reales instalados:

    .\.venv\Scripts\python.exe benchmark.py qwen3:8b

El benchmark usa la biblioteca local disponible: sus resultados no son una evaluación
competitiva ni idénticos entre bases de datos diferentes. Los reportes quedan locales.

## Procedencia y proyecto original

Se copió de forma controlada el snapshot de 60+15 cartas de Monored Rally, conservado
en data/deck.json con versión y hash. No se importa ni ejecuta código de C:\ai-mtgo.
Se revisaron sus contratos para una futura adaptación de XMage, replays, branching
y Rally heurístico; **no están integrados con el nuevo LLM**.
No se publican bases históricas, checkpoints ni resultados brutos del proyecto anterior.

El primer público de Deck Guides originó seis paráfrasis breves pendientes de revisión.
Su lista difiere de nuestra versión Axe. El video inicial se registra como referencia,
sin contenido inventado. Las fuentes se detallan en docs/research.md.

## Contenido privado y sincronización

Git incluye código, tests, documentación, dependencias y el deck versionado.
Excluye .env, credenciales, pesos, runtime descargado, entornos, bases SQLite,
videos, uploads, reports y cachés. Los reportes pueden contener preguntas privadas.
Respaldar data y uploads por separado con la aplicación detenida.

Para futuros cambios:

    git status
    git diff
    git add <archivos-revisados>
    .\.venv\Scripts\python.exe scripts\audit_staged.py
    git diff --cached
    git commit -m "Describe el cambio"
    git push origin main

No usar git add -f para pesos o datos privados. La sincronización es mediante
commits y pushes explícitos; no hay subida automática de conversaciones.
Un enlace privado sólo será legible desde ChatGPT si su conexión GitHub tiene acceso.

Estado real: [docs/PROJECT_STATUS.md](docs/PROJECT_STATUS.md).
Detalles: [arquitectura](docs/architecture.md), [investigación](docs/research.md).


## Revisión de interfaz y memoria (octubre 2026)

[Informe de controles y capturas](docs/AUDIT_FOLLOWUP.md) ·
[Diagnóstico A/B de Qwen3 8B](docs/MEMORY_EVALUATION.md).

La suite normal usa proveedores sustitutos, HTTP real y base temporal. Para incluir
el recorrido de corrección con Qwen3 8B real, iniciar Ollama y ejecutar en PowerShell:

    $env:MAGIC2_REAL_LLM='1'
    .\.venv\Scripts\python.exe -m pytest -q
    Remove-Item Env:MAGIC2_REAL_LLM

Las capturas de tests normalmente quedan en el directorio temporal. Para regenerar
las capturas QA publicables: definir MAGIC2_SCREENSHOTS como la ruta absoluta a
`docs/screenshots` antes de ejecutar `tests/test_browser.py`. Revisarlas antes de subir.
No son capturas de la biblioteca del usuario.

Para revisar una jugada en un video, abrir material y desplegar «Asociar una jugada
al video». Preparar un registro, completar sólo observaciones comprobables y guardar.
Es un editor JSON preliminar; guarda evidencia sin aprobar enseñanzas ni entrenar.
El comentario y el resultado posterior no forman parte del estado previo.


## Fase 2: partidas comentadas

En **Estudiar videos → Abrir material → Revisar decisiones comentadas** está el editor
guiado: estado previo, consulta de Qwen3 8B, revelación y revisión humana. No requiere
editar JSON. [Instrucciones, límites y primera sesión](docs/PHASE2.md).
Las candidatas no se aprueban automáticamente y los archivos reales no se publican.

## Visión temporal del video

El editor guiado incorpora **Analizar video automáticamente** con Qwen3.5 4B local.
Prepara propuestas editables; requiere revisar omisiones y errores antes de Qwen3 8B.
Instalar dependencias del lock (incluye Pillow) y obtener el catálogo con
`scripts/fetch_card_names.py`. [Uso, pruebas y límites](docs/TEMPORAL_VISION.md).
