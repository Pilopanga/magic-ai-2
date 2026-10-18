# Magic AI 2.0 — Decisiones de arquitectura
Fecha: 17 de octubre de 2026, Argentina.

Proyecto independiente. No se importan módulos del proyecto anterior: decks.ROOT,
engine.run_game, archivos de partida y varias cachés apuntan al repositorio histórico.
Importarlos y ejecutarlos ahora podría escribir en él. Por eso la Fase 1 sólo copia
controladamente la lista histórica y verifica hashes. El protocolo observado de
HumanController.choose_event(event, agents) recibe observation y actions; es el
punto previsto para un adaptador LLM futuro. Replays, branching, fixtures y Rally siguen
en C:\ai-mtgo. No se presentan como integrados con el LLM.

Módulos: store (SQLite y revisiones), media (PyAV/FFmpeg/faster-whisper), llm (Ollama),
app (FastAPI loopback), static (interfaz sin compilador ni recursos remotos).
Ollama portable usa puerto 11435 y modelos dentro de este proyecto. La web usa 8770.
Se descarga inicialmente; la inferencia habitual no requiere servicios remotos.
No hay ejecución de herramientas ni código propuesto por el LLM.

Conocimiento: cada lección posee versión de mazo, fuente, partición, estado previo,
incertidumbre, timestamp, acción, alternativas, comentario, interpretación, corrección,
revisor, puntuación, evidencia y modelo. SQLite conserva revisiones antes de editar.
La fuente completa fija train/validation/test. Duplicados binarios de videos se rechazan.
Distintas codificaciones del mismo video NO se detectan: el usuario debe asignar la misma
partición y referencia. Aún no hay exportación automática SFT/DPO.

Recuperación: búsqueda léxica estructurada, sin embeddings. Sólo aprobadas, train y
general/adaptation del deck solicitado; excluye fuente actual cuando se suministra.
No se recuperan campos after/outcome ni transcripciones sin revisar.
Los hechos estructurados known_at posteriores a decision_time se rechazan. Texto libre
no permite comprobar automáticamente que el humano no incluyó información futura:
esto sigue requiriendo revisión. La inspección visual recibe UN fotograma, sin frames
posteriores ni comentarios futuros. Nombres reconocidos son candidatos.
No se reconstruyen acciones legales de un video.

La segmentación de decisiones inicial usa palabras clave y entrega comentarios
candidatos, no decisiones óptimas. No conecta causalmente comentario y jugada.
Selección de fotograma manual a 960 píxeles de ancho. No hay detección automática de
escenas, seguimiento de cartas, OCR separado ni WhisperX todavía. El VLM reconoce
texto y objetos visibles, sin autoridad de reglas. Sólo se probó un negativo técnico,
no exactitud sobre cartas de MTGO.

Pausa/cancelación de ASR se comprueba entre segmentos; no interrumpe un kernel en curso.
Al detener la aplicación los procesos propios terminan; tareas inconclusas se marcan
interrumpidas al reiniciar. Reiniciar una transcripción no es reanudar desde un checkpoint.
No hay streaming ni cancelación fuerte de una consulta LLM; timeout 150 segundos.
Preguntas son independientes, con historial guardado, no chat multivuelta implícito.

Seguridad local: Host permitido, token por ejecución, comprobación Origin en escrituras,
sin CORS abierto. Archivos subidos con nombre aleatorio y hash, sin rutas arbitrarias.
No autenticación multiusuario; servicio exclusivamente loopback. Puntuaciones no son RL.
Los IDs seleccionados se validan contra alternativas aportadas; hasta integrar XMage
esas alternativas humanas NO son legalidad autoritativa.


## Revisión guiada (Fase 2)

`magic2/study.py` conserva sesiones, candidatas, revisiones previas y vínculos a
decisiones/enseñanzas. `static/study.js` ofrece el editor sin JSON. Los endpoints
`/api/study/{id}/prior`, `/analyze`, `/reveal` y `/review` separan las etapas.
La inferencia usa una lista explícita de campos previos y excluye la familia de la
fuente; no incorpora transcripciones ni fotogramas posteriores. Ver PHASE2.md.
