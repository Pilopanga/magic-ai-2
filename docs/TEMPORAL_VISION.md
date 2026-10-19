# Visión temporal local — prototipo revisable

## Uso

1. Estudiar videos → abrir el material de 1080p → Revisar decisiones comentadas.
2. Elegir una candidata y pulsar **Analizar video automáticamente**. La tarea sigue
   en el servidor si se cierra el diálogo; al volver se recupera el resultado terminado.
3. Revisar los fotogramas cronológicos y las ampliaciones de mano/campo. La propuesta
   llena el borrador si está vacío; una observación ya escrita nunca se sobrescribe
   automáticamente. El botón «Usar propuesta» permite reemplazarla explícitamente.
4. Corregir los campos, indicar revisor y confirmar que contienen sólo información
   previa. Consultar Qwen3 8B. No hace falta editar JSON.
5. Revelar comentario: se inicia la lectura posterior separada. Copiar las
   observaciones posteriores si sirven, corregir la jugada y guardar pendiente,
   aprobada o rechazada. Nada se aprueba ni entrena automáticamente.

Se conserva también la edición totalmente manual. Cambiar el corte exige guardarlo
antes de analizar. La referencia a la propuesta permite registrar campos corregidos;
esta métrica de edición textual NO equivale a precisión de cartas.

## Implementación y límites

`magic2/temporal.py` muestrea cada 2 segundos en ventanas de 10–30 s (UI: 20 s),
conserva extremos y añade cambios visuales grandes hasta el límite (UI: 3 frames).
Decodifica PTS anteriores o iguales al tiempo pedido, con corte previo de 100 ms.
Mantiene resolución nativa y crea recortes 2× del último instante. Los recortes no
aportan píxeles nuevos. Las regiones son una heurística de layout, no un detector.

Qwen3.5 4B en Ollama lee cada instante independientemente y luego mano/campo por
separado. El experimento conjunto con imágenes múltiples produjo orden incorrecto
u omisiones: se conserva para diagnóstico, no es la ruta de la interfaz. La API
[Ollama vision](https://docs.ollama.com/capabilities/vision) admite imágenes, pero
esto no garantiza seguimiento temporal. No se instaló otro runtime ni modelo grande.

La comparación de inventarios sólo señala posibles diferencias: no demuestra cartas
jugadas, sacrificios, objetivos ni cambios de zona. Las omisiones de permanentes no
significan campo vacío. Maná disponible, girado, fase y pila pueden faltar o ser
incorrectos. La reconstrucción automática completa de MTGO **no está validada**.

Nombres: catálogo público Scryfall, coincidencia exacta sin asumir decklist. Ejecutar
`.\.venv\Scripts\python.exe scripts/fetch_card_names.py` para obtenerlo localmente.
Sin catálogo los nombres quedan desconocidos. Una coincidencia prueba que la carta
existe, NO que esté en el video. Los nombres inventados se conservan como candidatos
para auditoría pero no entran en el borrador estratégico. Ninguna carta se confirma
por el modelo. Identificación probable/dudosa/desconocida se distingue en pantalla;
la confirmación humana actual corresponde al estado revisado, no a etiquetas por carta.

## Separación y preservación

La pasada previa no carga transcripción ni resultado. La posterior requiere una
consulta guardada y revelación en la interfaz. Sus resultados/fotogramas permanecen
ocultos hasta revelar. ASR se asocia por intervalos completamente contenidos en la
ventana; una frase cruzando el límite se omite, no se filtra al pasado. Esto es
alineación temporal, no reconocimiento semántico validado de la acción comentada.

SQLite conserva análisis, hashes de fuente/fotogramas, versiones, tiempos y revisiones.
Qwen8 recibe sólo texto previo revisado; no comentario, resultado ni enseñanzas de
la misma familia de fuentes. Las copias de resolución distinta conservan familia y
partición. No hay fine-tuning, promoción ni aprendizaje competitivo demostrado.
Videos, base, catálogo, capturas reales y resultados privados quedan fuera de Git.

## Verificación

Tests: orden temporal, recortes, filtrado de catálogo, ausencia de ASR previo,
bloqueo posterior, vínculo de corrección y navegador Chromium de extremo a extremo
con proveedores de prueba. El benchmark local real usa seis candidatas, con lectura
previa, consulta estratégica experimental sobre borrador NO confirmado y lectura
posterior. Guarda probes separados, sin convertirlos en enseñanzas revisadas.

Ejecutar `scripts/benchmark_temporal.py SOURCE_ID` sólo para una sesión ya preparada.
Presupuesto: seis casos, hasta tres fotogramas por lado y cinco llamadas visuales
por lado; seis consultas estratégicas. HTTP limitado a 180 s por llamada. Sin bucles
masivos ni entrenamiento. VRAM es pico del dispositivo e incluye otras aplicaciones.

En la primera ventana de 1080p se identificaron los siete nombres de la mano frente
a uno en 360p, según inspección visual del asistente, no evaluación humana independiente.
Omitió las dos tierras del campo. Las medidas humanas de precisión, acciones y número
de correcciones siguen pendientes. Más resolución ayuda a leer nombres; no resuelve
por sí sola la reconstrucción del estado.

## Diagnóstico 1080p (seis ventanas; no conjunto de evaluación independiente)

| Candidata | Previo (s) | Posterior (s) | Pico dispositivo (MiB) | Nombres de mano previos coincidentes* |
|---|---:|---:|---:|---:|
| 1 | 28.89 | 23.26 | 6709 | 7/7 |
| 4 | 20.80 | 20.49 | 6706 | 3/3 |
| 9 | 22.40 | 22.47 | 6681 | 4/4 |
| 14 | 19.72 | 22.44 | 6681 | 2/2 |
| 16 | 20.27 | 24.03 | 6680 | 4/4 |
| 18 | 19.46 | 25.02 | 6693 | 4/4 |

*Inspección visual del asistente de las seis capturas, no etiquetas de un humano
independiente. 24 nombres de mano coincidentes en total; NO es precisión global:
el campo fue omitido en las seis ventanas previas. También quedó fuera del
inventario una carta exiliada visible en la candidata 14. No se evaluó exhaustivamente
maná, objetivos, girado ni acciones. Estos resultados no justifican aprobar los estados.

Doce pasadas visuales y seis consultas Qwen8 de diagnóstico concluyeron sin error.
Las consultas sobre borradores no confirmados son probes privados y no enseñanzas.
46 tests pasaron y 2 integraciones optativas fueron omitidas; las doce pasadas reales
constituyen una ejecución separada del benchmark. Se conservaron exactamente los
265 registros existentes al inicio de esta continuación y los hashes de ambos videos.
Las capturas Chromium de QA, sin video real, quedan localmente en reports/temporal-ui.

Próximo paso: evaluar un extractor específico de permanentes/zonas con recortes
individuales y comparación humana, manteniendo esta lectura de mano como baseline.
No entrenar sobre propuestas incompletas ni confundir más nombres con comprensión
de las acciones. El historial humano de correcciones está listo, pero aún sin revisiones
humanas confirmadas para este experimento.
