# Modelos y herramientas — investigación inicial
Fuentes primarias consultadas el 17/10/2026:
- https://ollama.com/library/qwen3.5
- https://ollama.com/library/qwen3:8b
- https://ollama.com/library/qwen3.5:9b
- https://huggingface.co/Qwen/Qwen3.5-4B
- https://docs.ollama.com/windows
- https://github.com/SYSTRAN/faster-whisper
- https://huggingface.co/docs/peft/main/en/developer_guides/quantization
- https://huggingface.co/docs/trl/main/en/dpo_trainer

Qwen3.5 4B y Qwen3 8B: instalados con Ollama 0.40.6, GGUF Q4_K_M,
contexto 4096, temperature 0, semilla 17, thinking false, límite 650 tokens.
Digests exactos, respuestas y tiempos en reports/benchmark-*.json.
Licencias upstream Apache 2.0. No se descargó Qwen3.5 9B: candidato futuro,
no compatibilidad ni velocidad verificadas. Se investigó su disponibilidad;
el tamaño anunciado no equivale a consumo total de VRAM.

La RTX 5070 fue reconocida por Ollama mediante CUDA, compute 12.0. Driver 617.14.
PyTorch histórico 2.10.0+cu128 detecta CUDA; no se instaló ni entrenó PyTorch en el
entorno nuevo. Inferencia GGUF no demuestra compatibilidad de QLoRA.

PEFT documenta LoRA sobre modelos cuantizados; TRL permite preferencias DPO.
Antes de SFT será necesario probar el checkpoint exacto en Transformers/PEFT,
kernels y memoria con una minibatch. No se ha probado entrenamiento en estos 12 GB.
Unsloth se considera alternativa; su instalación Windows no se verificó en esta fase.
No se instalaron stacks de entrenamiento ni WSL adicionales.

faster-whisper 1.2.1 + CTranslate2 4.8.3 + PyAV 16.1.0.
PyAV 19 falló realmente con metadata_errors; dependencia fijada en requirements.lock.txt.
Whisper base CPU INT8, cuatro hilos, beam_size 3 y VAD. Modelo local descargado.
No se presume que CUDA acelere ASR: se optó por CPU para evitar competir con el LLM.
WhisperX queda reservado para alineación fina si los errores temporales lo justifican.
FFmpeg se distribuye mediante imageio-ffmpeg; PyAV inspecciona medios sin ffprobe separado.

Guía: https://deckguides.com/guides/pauper/mono-red-rally
Se leyó el primer público; se guardan seis paráfrasis breves y atribución, pendientes
de revisión. No se copió la guía completa ni se accedió a contenido restringido.
La lista publicada difiere: Synthesizer y End the Festivities main, sin Axe,
tres Reckless Impulse y sideboard diferente. No se transfirieron consejos de sideboard
como si fueran de nuestra lista. Mulligans/matchups detallados quedan pendientes.

Video: https://www.youtube.com/watch?v=AFvI8i8nZm0
Enlace registrado. No se obtuvo contenido ni metadatos fiables del video.
No hay descarga de YouTube implementada. Importar archivo autorizado o transcripción.
