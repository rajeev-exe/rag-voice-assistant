# Optional local generation

An older `generate.py` adapter already existed. V9 integrates it into active routing and gates it with `OLLAMA_ENABLED=false` (default), `OLLAMA_MODEL` (required) and `OLLAMA_BASE_URL=http://127.0.0.1:11434`. Only a loopback HTTP server is accepted. Requests specify CPU operation, two threads, context 2048, output 500 tokens and keep_alive=0. Hosted fallback still requires all existing authorization and free-generation settings.

Nothing is installed, downloaded or started automatically. After you choose a small model and review its license, commands you can run yourself are:

```sh
ollama serve
ollama list
ollama pull <model-you-choose>
```

Set these in your private `.env`, replacing the placeholder with an installed model:

```dotenv
OLLAMA_ENABLED=true
OLLAMA_BASE_URL=http://127.0.0.1:11434
OLLAMA_MODEL=<installed-model-name>
```

Measured host RAM: 7,708 MiB. One active backend with warmed BGE used 404,596 KiB RSS (395.1 MiB) at one observation. This is neither peak memory nor model-only usage. Ollama was disabled and no model was loaded, so Ollama RAM and concurrent Whisper+BGE+Ollama peak are NOT VERIFIED. The 2048-token local context can be too short for larger evidence sets; citation checks and fallback remain active. Keep the optional service off until its model fits the available memory budget. These are proposed setup commands, not actions performed in this session.
