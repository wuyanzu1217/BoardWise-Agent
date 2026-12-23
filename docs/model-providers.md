# Model providers / 模型接入

Default mode is fully offline: rules pick the tool, LSA + keyword retrieval
answers from the catalog, no network requests, no API key.

Setting `BOARD_PROVIDER` opts into a model. In every mode the model can only
*propose* one of the two whitelisted tools with the original question copied
verbatim; Python validates and executes. Draft answers are screened for
citation IDs and new numbers before they are shown.

| Provider | Where it runs | Needs | Tool calling |
| --- | --- | --- | --- |
| `offline` | — | nothing | rules only |
| `local` | loopback service (Ollama / LM Studio / vLLM) | `BOARD_CHAT` (+ optional `BOARD_EMBED`) | model proposes, validated |
| `deepseek-local` | loopback DeepSeek, e.g. Ollama | a pulled DeepSeek model | off by default; rules pick, model drafts |
| `deepseek` | DeepSeek cloud API | `BOARD_API_KEY` or `DEEPSEEK_API_KEY` | model proposes, validated |
| `cloud` | any OpenAI-compatible https endpoint | `BOARD_BASE_URL`, `BOARD_API_KEY`, `BOARD_CHAT` | model proposes, validated |

## DeepSeek cloud

```bash
export BOARD_PROVIDER=deepseek
export BOARD_API_KEY="sk-..."        # your key; never commit it
# optional: export BOARD_CHAT=deepseek-chat   (default)
python app.py
```

DeepSeek offers no embeddings API, so retrieval stays on local LSA +
keywords. The question and retrieved facts are sent to DeepSeek; the local
journal still stores only metadata, never the question or answer text.

## DeepSeek local (Ollama example)

```bash
ollama pull deepseek-r1:7b
export BOARD_PROVIDER=deepseek-local
# optional: export BOARD_CHAT=deepseek-r1:7b   (default)
python app.py
```

Local DeepSeek reasoning models do not reliably emit structured tool calls,
so this preset sets `BOARD_TOOL_MODE=off`: rules choose the tool, the model
only drafts a cited answer from retrieved facts. Set `BOARD_TOOL_MODE=auto`
to experiment; invalid tool requests fall back to rules automatically.
LM Studio works the same way with `BOARD_PORT` set to its server port and
`BOARD_CHAT` set to the loaded model name.

## Generic cloud (OpenAI-compatible)

```bash
export BOARD_PROVIDER=cloud
export BOARD_BASE_URL=https://your-provider.example/v1
export BOARD_API_KEY="..."
export BOARD_CHAT=your-chat-model
export BOARD_EMBED=your-embedding-model   # optional
python app.py
```

Non-loopback base URLs must be https, redirects are rejected, and the key
is sent only as an `Authorization: Bearer` header to that host.

## Verify a provider

```bash
python agent.py "A板墙宽4.2米要几张？"
python evaluate.py --model   # 46 fixed cases against the configured model
```

`evaluate.py --model` reports tool-route rate, request attempts and draft
coverage separately from the offline baseline. It is a fixed regression
fixture, not a blind test or a production accuracy claim.
