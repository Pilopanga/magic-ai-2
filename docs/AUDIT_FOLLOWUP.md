# Correcciones posteriores a la auditoría de c4f8b94

18 de octubre de 2026. Alcance: interfaz, trazabilidad y diagnóstico de recuperación.
No se entrenaron parámetros ni se modificó C:\ai-mtgo.

## Cambios comprobados

- `data-correct` contiene el ID real escapado. La prueba crea dos decisiones,
  recarga la web, verifica ambos IDs y corrige la primera. Antes fallaba este paso.
- Cambiar de decisión limpia los campos de la corrección anterior. Las correcciones
  reservadas anuncian que no se recuperarán para estudio.
- La referencia elegida no se pierde al actualizar la biblioteca. Se actualiza
  la transcripción abierta al terminar un trabajo, sin reiniciar el reproductor.
- Errores de JSON, lectura multimedia, fotograma y apertura de material visibles.
- Navegación vuelve al inicio y textos largos no desbordan la pantalla móvil.
- Registro manual de asociaciones temporales de video, independiente de enseñanzas.
- Base de tests aislada desde el import mediante MAGIC2_DATABASE; pytest ya no
  recopila copias de tests existentes en reports.

## Prueba de controles

Chromium real mediante Playwright, HTTP loopback con FastAPI y SQLite temporal.
No se interceptan las operaciones de persistencia ni la subida multipart. Videos
son clips técnicos generados para la prueba, no partidas. LLM/visión/worker tienen
sustitutos deterministas en la suite común; una prueba optativa usa Qwen3 8B real.

| Pantalla / controles | Resultado y alcance |
|---|---|
| Navegación: Estudiar, Enseñar, Jugar, Progreso | Apertura, contenido visible, escritorio y móvil sin desborde horizontal |
| Guardar enlace / Abrir material / Cerrar | Persistencia real; referencia no descarga contenido; enlace externo comprobado por href, no navegación externa |
| Archivo, permiso, título y partición | Subida de MP4 técnico y metadatos reales. Validación de contenido inválido y particiones en API |
| Transcribir / Pausar / Reanudar / Cancelar | Clicks reales y estados persistidos. Lanzamiento Whisper sustituido: no demuestra interrupción de un kernel ASR en curso |
| Reproductor / timeline / fotograma | Archivo servido, play/pause y seek por API del elemento, click en timestamp, JPEG decodificado real. No se prueba cada control interno nativo de Chromium |
| Analizar fotograma | Recorrido hasta enseñanza pendiente con proveedor visual sustituido; no mide reconocimiento MTGO |
| Importar transcripción | JSON inválido comprensible; persistencia válida; comentarios pendientes y timeline |
| Preparar / Guardar asociación | Registro temporal persistente; error por fotograma posterior; no crea enseñanza automáticamente |
| Buscar / filtrar / revisar / cerrar / guardar revisión | Filtrado, edición, aprobación y persistencia. Restricciones de aprobación y evidencia también en API |
| Consultar estado previo guardado | Rechazo de pendiente; consulta tras aprobar; familia y datos posteriores excluidos (tests API) |
| Selector de modelo / Consultar / alternativas | Selección instalada; errores de proveedor y formato; respuesta e historial; Qwen real en prueba adicional |
| Corregir decisión / enseñanza independiente / guardar enseñanza | ID exacto, limpieza de formulario, vínculo persistido y recuperación posterior. Probado también con Qwen real |
| Jugar | Sólo aviso de integración pendiente: no tiene botón que simule iniciar una partida |
| Progreso / modelos / deck | Conteos y diagnóstico visibles; cero actualizaciones de parámetros; snapshot conservado |

Los desplegables nativos, scroll y controles multimedia propios de Chromium no
constituyen una certificación de todos los navegadores. Las capturas usan datos
QA temporales; ninguna conversación de la biblioteca privada fue capturada.

## Capturas

| Vista | Escritorio | Móvil |
|---|---|---|
| Estudiar | [PNG](screenshots/study-desktop.png) | [PNG](screenshots/study-mobile.png) |
| Enseñar | [PNG](screenshots/teach-desktop.png) | [PNG](screenshots/teach-mobile.png) |
| Jugar | [PNG](screenshots/play-desktop.png) | [PNG](screenshots/play-mobile.png) |
| Progreso | [PNG](screenshots/progress-desktop.png) | [PNG](screenshots/progress-mobile.png) |
| Material | [PNG](screenshots/material-desktop.png) | [PNG](screenshots/material-mobile.png) |
| Revisión | [PNG](screenshots/editor-desktop.png) | [PNG](screenshots/editor-mobile.png) |

## Asociación visual preparada

En material de video: «Asociar una jugada al video». El editor JSON es una primera
herramienta avanzada, no un editor guiado ni reconocimiento automático.
`Reconstruction` asocia timestamp, fotograma anterior, comentario con instante de
observación, acción observada, observaciones previas, desconocidos, estado posterior,
confianza, revisor y evidencia. Cada registro conserva hash de fuente, mazo y split.
Ausencia de evidencia se expresa mediante null/lista vacía/desconocido.

Los tiempos deben ser finitos, estar dentro del video y respetar su orden.
`prior_payload()` utiliza una lista explícita: tiempo, fotograma anterior,
observaciones previas y desconocidos. Nunca incluye comentario, acción, resultado
ni justificación posterior. El backend no convierte registros en lecciones.
No se recalcula el pasado con fotogramas futuros. Un humano aún puede transcribir
incorrectamente información futura en texto previo: se necesita revisión de contenido.

Pendientes: reconocimiento MTGO con video real autorizado, asociación automática,
editor guiado, revisión de semántica temporal y validación con motor autoritativo.

## Evaluación de memoria

Ver [MEMORY_EVALUATION.md](MEMORY_EVALUATION.md). No se observó beneficio en acciones;
la recuperación añadió un rechazo por ID de acción inválido. La barrera de validación
funcionó. No se cambió el modelo ni se reintentó para mejorar el número reportado.
