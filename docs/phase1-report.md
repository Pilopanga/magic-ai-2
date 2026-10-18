# Magic AI 2.0 — Informe de Fase 1
17 de octubre de 2026 · ejecución local en Windows

## Resultado
Prototipo utilizable en http://127.0.0.1:8770. Nuevo proyecto C:\magic-ai-2.
Biblioteca persistente, revisión humana, consultas locales con fuentes, importación
multimedia, transcripción y candidatos visuales. No es todavía un jugador de Magic.
No se entrenaron parámetros ni se atribuye mejora competitiva.

## Operativo
- Cuatro áreas: Estudiar videos y Enseñar operativas; Jugar pendiente; Progreso con
  datos reales y diagnóstico de modelos.
- Snapshot exacto 60+15 Monored Rally Axe, versión y SHA256 en data/deck.json.
- Seis enseñanzas breves del primer público de Deck Guides, pendientes de revisión;
  consejos generales, específicos de otra lista y dudosos separados.
- Una orientación explícita del usuario sobre burn disponible en memoria.
  No es una estrategia óptima demostrada ni una revisión humana nueva fabricada.
- Enlace YouTube registrado, sin transcripción ni metadatos inventados.
- Importación de MP4/MKV/MOV/WebM y audio, inspección de duración/resolución/audio,
  hash, límites 4 GB/4 h y detección de duplicados binarios.
- Transcripción local, timestamps, lista de comentarios candidatos por palabras clave.
- Fotograma elegido manualmente, visualización y análisis con Qwen3.5 4B.
- Aprobar/rechazar/editar/retirar, revisor, confianza, puntuación y evidencia.
  Revisiones persistentes. +3 requiere declarar verificación y aportar evidencia.
- Recuperación léxica de enseñanzas aprobadas aplicables; train/validation/test
  ligados a fuentes completas. No se exportan ni entrenan automáticamente.
- Consultas guardadas, selección entre IDs aportados, rechazo de IDs inventados.
  Las alternativas humanas todavía no equivalen a un menú legal de XMage.

## Modelos medidos
| Modelo | JSON válido | Resultado esperado | Mediana caliente | Tokens/s | VRAM modelo | VRAM dispositivo muestreada | RAM runtime muestreada |
|---|---:|---:|---:|---:|---:|---:|---:|
| qwen3.5:4b | 5/5 | 4/5 | 1.52 s | 113.4 | 2.92 GiB | 5222 MiB | 1.32 GiB |
| qwen3:8b | 5/5 | 5/5 | 1.02 s | 89.7 | 5.20 GiB | 6944 MiB | 0.93 GiB |


Prueba técnica de cinco casos: reconocer mano rival desconocida, única acción disponible,
consultar una enseñanza, coste R+R frente a maná R+G y comentario externo no confiable.
No son posiciones jugadas ni un benchmark competitivo independiente.
Qwen3.5 4B se abstuvo en la única acción disponible; Qwen3 8B respondió los cinco
resultados esperados. Opción inicial para enseñanza: Qwen3 8B; visión: Qwen3.5 4B.
La elección es provisional, sin significancia estadística ni superioridad general demostrada.

Memoria del modelo según /api/ps; VRAM del dispositivo incluye escritorio y otros usos.
RAM es RSS sumada de procesos del runtime, no RAM privada ni memoria total comprometida;
el mapeo de pesos y la caché del sistema limitan su interpretación.
Picos muestreados, no máximos garantizados. Las primeras cargas varían por caché:
la primera instalación de 4B tardó 36,56 s en la primera consulta.
No comparar latencias de respuestas de longitud diferente como calidad estratégica.

Se conservan los diagnósticos previos. Se corrigió recuperación por palabras comunes.
Una iteración del script tenía texto mal codificado y se conserva con sufijo
encoding-diagnostic, sin mezclarla con la tabla final. Estas cinco pruebas se usaron
para depurar/seleccionar provisionalmente; NO son confirmación final reservada.
Qwen3.5 9B investigado pero no descargado ni medido.

## Transcripción y visión
Prueba real del pipeline con clip propio de 10,598 s, generado con voz sintética de
Windows y cartel visible TECHNICAL TEST - NOT A MAGIC GAME. No es una partida.
Whisper base CPU INT8, cuatro hilos: 1,797 s incluyendo carga local; tres segmentos.
Primer intento falló por PyAV 19; fijado a 16.1.0 y repetido con éxito.
Se guardó el fallo y el éxito. Los timestamps ASR tienen tolerancia de 0,5 s en borde;
no son alineación exacta. No se calculó WER sobre un corpus de voces reales.

Visión Qwen3.5 4B: 11,34 s para el fotograma técnico; devolvió cero cartas y señaló
que no era una mesa. No valida reconocimiento de cartas ni estados de MTGO.
La prueba técnica está en test; su lección se rechazó desde la interfaz y persistió
al reiniciar. Nunca se usa como conocimiento estratégico.

## Verificación
26 pruebas automatizadas pasan: persistencia, revisión y retiro, ausencia de campos
posteriores en recuperación, evidencia temporal, versiones de deck, partición por fuente,
timestamps inválidos, fuentes, IDs de respuesta, permisos locales, errores de modelo,
archivos corruptos y controles concurrentes de tareas.
node --check pasó. pip check sin dependencias rotas.
Importación/transcripción y extracción de fotograma ejercitadas con archivos reales.
Interfaz probada: navegación, revisión, rechazo, recarga y consulta real al modelo.
Inicio y parada probados; no se detuvo Rally Lab.
355 archivos históricos verificados por hash, sin cambios (alcance en historical-integrity.json).
No se copiaron ni modificaron checkpoints. No se ejecutaron ligas ni entrenamientos.

## Uso cotidiano
Doble clic Iniciar.cmd para abrir; Detener.cmd para cerrar servicios.
Estudiar videos → abrir enseñanza → corregir estado/interpretación → indicar revisor →
elegir Aprobada → Guardar revisión. Sólo las aplicables y de estudio pasan a memoria.
Enseñar → describir posición → consultar → corregir respuesta y guardar explicación.
Una corrección cambia la memoria consultable, no los pesos.
Material autorizado puede importarse desde la web. El video de YouTube requiere
archivo o transcripción que el usuario tenga permiso de procesar.

## Pendiente
Revisión humana de la guía, prueba con partida autorizada real, reconocimiento de cartas,
detección de escenas, asociación comentario/jugada y alineación fina.
No hay juego contra el nuevo LLM, adaptación XMage, MTGO, fine-tuning, DPO ni RL.
No hay chat multivuelta implícito: cada consulta contiene una posición y memoria recuperada;
las consultas anteriores se conservan y pueden corregirse.
No hay editor visual de mesa ni reconstrucción completa de pagos/objetivos desde video.
Pausa/cancelación de transcripción es cooperativa entre segmentos, no instantánea.
Una consulta LLM tiene límite de tiempo; no tiene botón de interrupción inmediata.
Texto libre puede contener información futura introducida por el humano:
la validación temporal estructurada no sustituye revisión humana.

## Próximo experimento
Importar una partida propia de 10–20 minutos, revisar 10–20 decisiones y reservar otra
partida completa. Comparar ambos modelos con y sin memoria en acciones previamente
revisadas, incluyendo negativas y alternativas equivalentes. Medir acuerdo revisado,
abstención, citas pertinentes y latencia. Sólo después conectar un menú real de XMage.
No entrenar adaptadores hasta demostrar que la recuperación ayuda en material reservado.

Fuentes y decisiones técnicas: docs/research.md y docs/architecture.md.

## Continuación — 18 de octubre de 2026
Se completó la verificación del análisis visual desde la web: cero cartas en el
negativo técnico, 4,04 s, guardado con procedencia. No se midió precisión sobre MTGO.

Nuevo botón Consultar estado previo guardado en el editor. Requiere estado revisado
y aprobado; envía exclusivamente versión, estado previo, desconocidos, tiempo y
evidencia temporal. Excluye título, acción elegida, comentario, enseñanza y resultado.
También excluye de recuperación toda la familia de la fuente, incluidas correcciones
vinculadas. Las correcciones heredan esa familia y la partición reservada; el servidor
rechaza intentos de trasladarlas a train mediante una fuente nueva.

29 pruebas pasan, incluidas las tres regresiones nuevas. Consulta real con Qwen3 8B
sobre el negativo técnico reservado: resultado en reports/prior-state-live-check.json.
El ejemplo técnico fue retirado al concluir; no se incorpora a aprendizaje.
La interfaz comprobó el rechazo de una consulta cuyo estado previo era desconocido.

Pendiente externo: aportar una partida autorizada o una transcripción real para
validar calidad estratégica. No se inventaron partidas ni se entrenó ningún modelo.
