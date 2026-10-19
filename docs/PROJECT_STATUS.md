# Estado real del proyecto

Actualizado: 18 de octubre de 2026. Prototipo local con revisión guiada de Fase 2, sin aprendizaje
competitivo demostrado y sin entrenamiento de parámetros.

## Operativo y comprobado

- Backend FastAPI, frontend local y SQLite persistente.
- Snapshot exacto Monored Rally Axe 60+15, versión rally-axe-v1.
- Fuentes, revisiones, aprobación/rechazo/retiro y correcciones vinculadas.
- Recuperación léxica de enseñanzas aprobadas con aislamiento de particiones.
- Consultas a Qwen3 8B y Qwen3.5 4B en Ollama local, respuestas estructuradas.
- Validación de IDs y fuentes: rechaza identificadores inventados.
- Importación local de medios, metadatos, transcripción Whisper y fotogramas.
- Consulta del estado previo con exclusión de datos posteriores y de la misma
  familia de material. Las correcciones no pueden escapar a la partición reservada.
- Inicio/parada Windows. Servicios sólo loopback.
- Auditoría posterior: 34 tests pasaron incluyendo navegador y Qwen3 8B real.
  Sin MAGIC2_REAL_LLM, la prueba real queda omitida. Ver AUDIT_FOLLOWUP.md.
- Correcciones del historial vinculadas al ID real, con prueba de recuperación posterior.
- Registro manual temporal de video con separación explícita de información posterior.

## Prototipos: no confundir con capacidades verificadas

- Segmentación por palabras clave: detecta comentarios, no decisiones óptimas.
- Visión: produce candidatos sin comprobar legalidad ni reconstrucción completa.
  Sólo se probó un negativo técnico, no exactitud de cartas en partidas reales.
- El clip ASR de prueba era voz sintética y cartel, no una partida; quedó excluido
  de aprendizaje. No se publica el clip ni su base local.
- Cinco diagnósticos técnicos dieron 4/5 resultados esperados con Qwen3.5 4B y
  5/5 con Qwen3 8B. Muestra de depuración, no evaluación independiente.
- Las alternativas del usuario no son un menú autoritativo de XMage.
- Explicaciones generadas no son inspección del razonamiento interno.

## Pendiente

Partida autorizada real y revisión humana de ejemplos; reconocimiento robusto de
cartas; detección de escenas; alineación fina; asociación comentario/jugada;
chat multivuelta; editor visual de mesa; integración XMage y juego humano vs LLM.
Fine-tuning, DPO, PPO, control de MTGO y promoción competitiva no implementados.
No hay exportador SFT/DPO automático ni migraciones versionadas.

## Problemas y límites conocidos

- PyAV 19 falló con faster-whisper: fijado a 16.1.0 en el lock.
- ASR tiene tolerancia temporal, no alineación exacta.
- Pausa/cancelación cooperativa entre segmentos; un kernel en curso puede demorar.
- Consultas LLM tienen timeout, sin interrupción inmediata desde la web.
- Recuperación léxica puede omitir enseñanzas relevantes.
- Datos futuros escritos en texto libre requieren revisión humana.
- Duplicados de video recodificados no se detectan por hash.
- Un estado revisado o un punto humano no demuestra optimalidad.
- Las etiquetas Ollama pueden cambiar; registrar el digest para experimentos.
- El instalador de un clon requiere descargas iniciales. No se prueba entrenamiento
  CUDA/QLoRA por haber comprobado inferencia CUDA.
- Importar magic2.app inicializa la base configurada. La suite ahora configura una
  base temporal antes de importar, sin inicializar la biblioteca del usuario.
- No hay autenticación multiusuario: no exponer a la red.
- Los informes históricos mencionan artefactos locales excluidos del repositorio.

## Próxima prueba recomendada

Una partida propia/autorizada de 10–20 minutos, 10–20 decisiones revisadas y otra
partida completa reservada. Comparar modelos con/sin memoria, medir abstención,
alternativas aceptables, pertinencia de citas y latencia. Integrar después un
menú real de XMage con rutas aisladas del repositorio histórico.


## Resultado de recuperación posterior a auditoría

Ocho ejercicios nuevos: A sin recuperación 8/8 acciones esperadas; B con recuperación
7/8 y un rechazo por ID inválido. Una sola orientación aprobada, sin beneficio
competitivo demostrado. Medianas de respuestas aceptadas: 0,945 / 1,381 segundos.
Citas válidas por ID no garantizan pertinencia. Persisten explicaciones con falsa
incertidumbre y limitaciones léxicas. Ver MEMORY_EVALUATION.md; no hubo fine-tuning.


## Fase 2 — flujo guiado operativo

Sesiones de video con estado previo revisado, consulta textual a Qwen3 8B sin ASR ni
resultado, revelación explícita y aprobación/rechazo persistente. Sesión local de
18 candidatas preparada; todas pendientes de revisión humana. Video de 43:11 y
652 segmentos preservados. 41 tests con las integraciones optativas reales pasaron.
El editor no requiere JSON; el registro JSON anterior continúa disponible como
herramienta avanzada. Detección de comentarios y alertas de nombres siguen siendo
preliminares. Reconocimiento MTGO, optimalidad de las jugadas y aprendizaje competitivo
no están validados. Ver [PHASE2.md](PHASE2.md).

## Visión temporal — prototipo integrado

Lectura cronológica local, borrador editable, historial de propuestas y correcciones,
separación previa/posterior y pruebas Chromium implementadas. Copia 1080p preservada
como fuente separada: 504 segmentos, 18 candidatas con las mismas ventanas. La copia
360p y sus 652 segmentos no se reemplazaron. Reconocimiento de mano mejor en el primer
caso inspeccionado; campo, acciones y precisión global siguen sin validar. No hay
enseñanzas automáticamente aprobadas ni entrenamiento. Ver TEMPORAL_VISION.md.
