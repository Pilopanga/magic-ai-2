# Qwen3 8B: diagnóstico A/B de recuperación

18 de octubre de 2026. Ocho ejercicios analíticos nuevos, no partidas XMage ni
estados reconstruidos de video. Condiciones y acciones esperadas se fijaron antes
de inferir en `tests/fixtures/memory_holdout.json`. No proceden de enseñanzas,
transcripciones o correcciones guardadas. Las reglas relevantes se explicitan en
los ejercicios; esto evalúa seguimiento de condiciones y contratos, no dominio competitivo.

A: sin memoria. B: recuperación de la biblioteca aprobada, congelada antes del lote.
Sólo había una enseñanza aprobada aplicable: orientación general sobre valor de burn,
sin ejemplos concretos ni optimalidad demostrada. No se aprobaron nuevas enseñanzas.
Los tres ejercicios no relacionados con burn son controles sin recuperación efectiva.

Mismo Qwen3 8B Q4_K_M, digest
`500a1f067a9f782620b40bee6f7b0c89e17ae61f686b92c24933e4ca4b2b8b41`.
Temperatura 0, seed 17, contexto 4096, límite 650 tokens, think=false.
Calentamiento descartado, orden A/B alternado por caso, 16 consultas medidas.
No se ajustaron prompts ni se seleccionó checkpoint según estos resultados.

| Métrica | A sin recuperación | B con recuperación |
|---|---:|---:|
| Acción esperada y respuesta aceptada | 8/8 | 7/8 |
| Respuestas rechazadas | 0 | 1 |
| IDs de citas válidos entre citas aceptadas | No aplica (0 citas) | 4/4 |
| Casos incompletos con abstención e incertidumbre aceptadas | 2/2 | 1/2 (el otro fue rechazado) |
| Mediana de latencia de respuestas aceptadas | 0,945 s | 1,381 s |

Duración total 27,81 s, incluyendo calentamiento. La primera versión del harness no
registró la latencia individual del rechazo; se excluye de esa mediana, limitación
que impide una comparación completa de latencia. El harness ahora registra duración
de cada intento incluso fallido. Resultados originales preservados, no reemplazados.

| Caso | A | B | Recuperación en B |
|---|---|---|---|
| Finisher inmediato | face | face | Orientación burn |
| Removal para sobrevivir | remove | remove | Orientación burn |
| Mesa, prioridad y maná desconocidos | null | Rechazo por acción fuera del menú | Orientación burn |
| Sin maná disponible | pass | pass | Orientación burn |
| No atacar para conservar criatura | none | none | Ninguna |
| Ataque sólo con voladora | flying | flying | Ninguna |
| Sin objetivos observados | null | null | Orientación burn |
| Expiración de permiso de exilio | expires | expires | Ninguna |

## Pertinencia, citas e incertidumbre

Revisión cualitativa de las respuestas, no juez independiente ni etiquetas óptimas:

- Recuperó la orientación burn en 5/5 casos temáticos; 0/3 controles. Pertinencia
  temática 5/5, pero esa enseñanza general no resuelve costes ni prueba líneas concretas.
- Cuatro citas existentes y suministradas; eso valida procedencia, no soporte lógico.
  Finisher y ausencia de objetivos guardan relación temática con la orientación (2/4).
  En supervivencia, la explicación invoca habilitar ataques cuando el objetivo era
  defenderse (1/4 desajuste contextual). En falta de maná la cita no sustenta el coste
  o su pago (1/4 innecesaria). No corresponde informar 100% de citas estratégicamente correctas.
- Las 15 respuestas aceptadas contienen una lista de incertidumbres. Varias contradicen
  datos explícitos: el caso de finisher pregunta por prevención que ya estaba descartada;
  el caso sin maná dice que no se informó disponibilidad cuando sí se informó.
  Contar elementos de incertidumbre no mide calibración. No se estima ECE ni confianza
  probabilística porque el modelo no produce probabilidades calibradas.
- Incluso A/B sin recuperación no fueron idénticos en toda la prosa. Seed y temperatura
  no garantizan determinismo bit a bit del runtime GPU. Acciones coinciden en los controles.

No hay evidencia de aprendizaje estratégico. Tampoco ocho ejercicios permiten
concluir degradación general por recuperación. El rechazo es un fallo de contrato
observado y contenido por validación, no una acción ejecutada. No hubo partidas,
actualizaciones de parámetros ni promoción de política.

## Reproducción y próximo paso

Con Ollama iniciado: `python scripts/evaluate_memory.py --output reports/memory-ab-NUEVO.json`.
El script se niega a sobrescribir resultados. El JSON local guarda snapshot de
recuperación, respuestas, digest, errores, semillas y hash del corpus; queda excluido
de Git porque una biblioteca futura puede contener texto privado. El resumen público
no contiene bases ni conversaciones privadas.

La evaluación reutilizada para depurar deja de ser confirmatoria. Antes de afirmar
mejora: revisar 10–20 enseñanzas específicas de material autorizado, fijar otras
posiciones independientes y una rúbrica de soporte de citas/abstención, repetir A/B
sin cambiar el modelo. Primero resolver seguimiento de hechos explícitos e IDs de
acción, luego ampliar la muestra. No se recomienda fine-tuning todavía.
