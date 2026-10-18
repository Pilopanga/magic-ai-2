# Fase 2: revisión de partidas comentadas

## Estado y preservación

Se verificó localmente el video importado por el usuario (43:11): archivo disponible,
hash SHA256 coincidente con el importado, transcripción Whisper completada con 652
segmentos hasta 2591,19 s; duración de archivo 2591,323719 s. Whisper registró 229,42 s
de procesamiento e idioma inglés. Esto verifica integridad y finalización, no precisión
completa del reconocimiento de voz.

Se creó una copia consistente de SQLite en reports antes de preparar la sesión.
No se borraron ni reemplazaron el video, la transcripción ni las enseñanzas existentes.
No se modificó C:\ai-mtgo. Archivos, fotogramas y transcripciones reales permanecen
locales y excluidos de GitHub. Las capturas de prueba con el video real también son locales.

## Cómo revisar desde la interfaz

1. Abrir http://127.0.0.1:8770/ → **Estudiar videos**.
2. En **Liga grabada de Monored Rally**, elegir **Abrir material**.
3. Elegir **Revisar decisiones comentadas**. La sesión inicial ya tiene 18 candidatas.
4. Abrir una candidata. Revisar y ampliar el fotograma anterior. Ajustar el tiempo
   hacia atrás si la jugada ya comenzó. El corte no puede avanzar dentro del comentario.
5. Describir sólo estado observable: vidas, mano propia legible, mesa, maná, pila y
   prioridad. Marcar datos desconocidos. Escribir nombre de revisor y confirmar que
   no se está usando información posterior. No hay reconocimiento automático de la mesa.
6. **Analizar estado previo con Qwen3 8B** guarda la observación y consulta el modelo.
   Debe estar iniciado Ollama y descargado qwen3:8b. Un error permite reintentar;
   no revela automáticamente el comentario. Guardar borrador no consulta al LLM.
7. **Revelar jugada y comentario** muestra ASR original, alertas de nombres y el clip.
   **Reproducir ventana comentada** se detiene al final del intervalo seleccionado.
   Usar el fotograma posterior para verificar lo que realmente ocurrió.
8. Completar acción observada, comentario corregido, estado posterior, enseñanza,
   excepciones y corrección a Qwen. Elegir pendiente, aprobada o rechazada y guardar.
   El texto ASR original sigue intacto; las revisiones quedan versionadas.
9. Para aplicar la enseñanza a nuestro mazo, verificar las diferencias de lista,
   elegir **Adaptada a Rally Axe** o **General** y confirmar aplicabilidad.
   Por defecto queda **Sólo variante del video**, fuera de la recuperación de Axe.

Reabrir la sesión conserva borradores, consulta, revelación y revisión. Modificar
el estado previo invalida su consulta asociada y exige una nueva. Si el comentario
ya se reveló, la interfaz lo advierte: esa revisión humana ya no es ciega.

## Sesión inicial

18 ventanas seleccionadas a partir de comentarios del material, no etiquetas óptimas:

| Tiempo aproximado | Tema para revisar después de la consulta |
|---|---|
| 01:32 | Desarrollo temprano |
| 01:49 | Burn, criatura y uso del maná |
| 02:17 | Secuencia de Bushwhacker |
| 02:46 | Metalcraft y límites del burn |
| 02:56 | Removal antes de combate |
| 03:24 | Ataques |
| 04:42 | Conservar burn |
| 05:00 | Rally y recursos |
| 05:49 | Ataque selectivo |
| 06:12 | Timing de Metalcraft |
| 06:46 | Exilio y removal |
| 07:09 | Conservar Fireblast |
| 07:39 | Artefactos y maná |
| 07:56 | Bushwhacker sin kicker |
| 08:44 | Evitar desperdiciar recursos exiliados |
| 37:40 | Preparar turno explosivo |
| 38:49 | Relic y Tomb Raider |
| 40:37 | Reservar maná para responder |

Los temas no aparecen en el selector antes de revelar, para evitar sugerir la
jugada al revisor. No leer esta tabla si se busca una revisión humana sin pistas.
Los límites son aproximados; deben verificarse en la imagen. Las observaciones
previas están inicialmente vacías y todas las candidatas quedaron pendientes.
No se aprobaron ejemplos en nombre del usuario.

## Voz, nombres y lista

El detector encontró 16 segmentos con coincidencias en un diccionario pequeño de
posibles errores. Por ejemplo, variantes de Burning-Tree Emissary, Voldaren Epicure,
Goblin Tomb Raider y Birchlore Rangers. Son sugerencias de corrección, nunca reemplazos
automáticos. No constituyen una estimación de WER ni una auditoría exhaustiva del audio.

El comentario inicial menciona Experimental Synthesizer, Wrenn's Resolve y Fireblast.
Eso indica diferencias respecto de nuestro snapshot Axe. La lista completa del video
no está verificada; no se creó una versión ficticia ni se modificó la decklist actual.
La información desconocida o ilegible debe permanecer como tal.

## Separación temporal y procedencia

`magic2/study.py` guarda sesiones y casos como nuevos tipos de registros en el esquema
existente. Conserva fuente, hash del archivo, ID de transcripción, intervalos y split.
Crear de nuevo una sesión de la misma fuente devuelve la existente, sin borrar revisiones.
Para videos nuevos hay selección preliminar por patrones de comentarios; no implica
comprensión visual ni optimalidad y puede producir menos candidatas que las solicitadas.

La consulta usa exclusivamente `before`, `unknown`, tiempo de corte y observación
fechada en el fotograma previo. No recibe título, categoría de la candidata, ASR,
acción real, fotograma posterior, revisión ni resultado. Qwen3 8B es textual: el humano
transcribe lo visible; el modelo no recibe la imagen. Se excluye de la recuperación
la familia completa del video, incluidas sus correcciones. No se presenta un menú
legal inventado: las sugerencias textuales no son acciones validadas por XMage.

El backend exige una consulta guardada antes de revelar. Si cambia la revisión
previa durante una inferencia, la respuesta no se vincula como análisis vigente.
Revisiones conservan el split del video; sólo enseñanzas aprobadas, de train y
aplicables a Axe pueden recuperarse en consultas de otras fuentes. El comentario
corregido permanece separado del ASR original. No hay entrenamiento automático.

Límite: una persona puede incluir sin querer datos posteriores en un campo previo.
La validación temporal no puede demostrar la semántica de texto libre. La confirmación
humana y el registro de exposición son necesarios; no garantizan ausencia de sesgo.

## Pruebas y próximos pasos

41 pruebas pasaron con MAGIC2_REAL_LLM=1, incluidas dos rutas de navegador con Qwen
real, guardado/reapertura, aprobación/rechazo, exclusión temporal/familiar, cambios
concurrentes y persistencia. Los tests usan bases y clips técnicos temporales.
Separadamente se abrió la sesión real en Chromium: 18 entradas, fotograma decodificado,
comentario oculto antes del análisis, cero errores JavaScript y sin desborde móvil.
Se inspeccionaron cinco fotogramas reales: esto no valida reconocimiento MTGO.

Pendiente: revisión humana de estas 18 candidatas, nombres verificados contra audio,
alineación fina de acción, lista completa del video y una segunda partida reservada
para evaluación. Primero medir calidad de ejemplos y soporte de las explicaciones.
No se hicieron fine-tuning, PPO, cambios de pesos ni afirmaciones de mejora competitiva.
