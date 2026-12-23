# BoardWise-Agent | 材知

**Local-first enterprise product knowledge assistant — hybrid retrieval, bounded tools, traceable answers and evaluation.**

[中文文档](README.zh-CN.md) · [Architecture](#architecture) · [Interactive offline replay](docs/demo.html) · [Demo video](docs/assets/demo.mp4)

[![Offline tests](https://github.com/wuyanzu1217/BoardWise-Agent/actions/workflows/ci.yml/badge.svg)](https://github.com/wuyanzu1217/BoardWise-Agent/actions/workflows/ci.yml) ![Offline regression test data](https://img.shields.io/badge/regression-46%2F46-21845d) ![Tests](https://img.shields.io/badge/local_tests-11%2F11-21845d) ![Python](https://img.shields.io/badge/Python-3.11%2B-3371a8) ![License](https://img.shields.io/badge/license-MIT-576e75)

![BoardWise public demo: actual offline API output visualization](docs/assets/overview.png)

## Why this project

Product consulting often requires staff to cross-check specifications, distinguish similar products, calculate quantities, and verify uncertain information. BoardWise turns these tasks into a small, auditable knowledge assistant. This repository is a public, local prototype using a wholly fictional catalog: 3 product families, 42 knowledge entries, and a reproducible evaluation set. It contains no former employer documents, customer records or actual commerce data.

## What it does

- **Hybrid retrieval:** Chinese character n-grams, TF-IDF/BM25 keyword scores and 32-dimensional LSA (or an optional local embedding model); persistent vectors in SQLite.
- **Bounded tools:** `search_notes` and `estimate_panels`. In offline mode rules select a tool. With a compatible local LLM, structured tool requests are validated against the original question and the same rule-based intent.
- **Traceable answers:** final references include source IDs and excerpts; incompatible products and unverified facts are handled by product/topic rules and review states.
- **Engineering controls:** numeric/citation checks on optional drafts, model-request fallback, local event journal, manual feedback and regression evaluation.
- **Reproducible demo:** no API key, no external model request in the default offline mode.

## Demo

The figures below render actual local API responses. They are explanation cards, not browser screenshots. The full video is a 60-second captioned replay (no audio). Download [demo.html](docs/demo.html) and open it locally for a clickable replay; use the Python app for live questions.

| Hybrid retrieval & evidence | Deterministic tool calculation |
| --- | --- |
| ![Retrieval trace](docs/assets/retrieval.png) | ![Calculation trace](docs/assets/calculation.png) |
| Uncertain input | Offline evaluation |
| ![Review trace](docs/assets/review.png) | ![Evaluation](docs/assets/evaluation.png) |

## Architecture

![Architecture](docs/assets/architecture.svg)

The vector candidate list is diagnostic. The final reference selection blends vector and keyword scores, then applies product/topic constraints across the catalog. The calculator also reads the applicable width and applies deterministic unit conversion and rounding. SQLite is a lightweight vector store here; there is no dedicated ANN/vector database.

## Quick start

Tested locally with Python 3.12 and installed dependencies. Recommended Python 3.11 or 3.12.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py --no-browser
```

Windows PowerShell: use `python -m venv .venv`, then `.\.venv\Scripts\python.exe -m pip install -r requirements.txt` and `.\.venv\Scripts\python.exe app.py --no-browser`. On Mac, `bash 启动Mac.command` also sets up the virtual environment.

Open **http://127.0.0.1:8765**. Stop with Ctrl+C. The Chinese-language UI has chat, catalog, review queue, and an evaluation/log dashboard.

Try:

| Question (Chinese) | Expected behavior |
| --- | --- |
| A板和B板宽度都能定制吗？ | Compare evidence for both fictional products |
| A板墙宽4.2米要几张？ | 4200 ÷ 1000, round up to 5 sheets under stated assumptions |
| A板墙宽4.2米有门窗要几张？ | Review required; no numeric estimate |
| A板导热系数是多少？ | No supporting reference; ask for material |

```bash
python agent.py "A板墙宽4.2米要几张？"
python evaluate.py
python -m pip install -r requirements-dev.txt
python -m unittest -v
```

## Evaluation (offline public fixture)

| Metric | Observed result | Meaning |
| --- | ---: | --- |
| Business regression | 46/46 | Exact states and reference sets, plus designated calculation text |
| Top-3 vector hit | 37/41 | At least one expected reference among vector candidates for questions with expected refs |
| Answer-point checks | 10/10 | Regular-expression checks of selected curated answers |
| Unit and HTTP tests | 11/11 | Tool protocol stubs, boundary handling, persistence, and API contracts |
| Real LLM evaluation | Not performed | No production accuracy claim |

See [validation notes](docs/validation.md). GitHub Actions runs the offline test suite and regression evaluation on Ubuntu and macOS (Python 3.11/3.12) for every push.

## Optional models: local, DeepSeek, or cloud

The default is fully offline. Setting `BOARD_PROVIDER` opts into a model;
see [model providers](docs/model-providers.md) for full instructions.

```bash
# DeepSeek cloud API
export BOARD_PROVIDER=deepseek
export BOARD_API_KEY="sk-..."          # never commit a real key
python app.py

# DeepSeek local via Ollama (rules pick the tool, model only drafts)
ollama pull deepseek-r1:7b
export BOARD_PROVIDER=deepseek-local
python app.py

# Any OpenAI-compatible cloud endpoint
export BOARD_PROVIDER=cloud
export BOARD_BASE_URL=https://your-provider.example/v1
export BOARD_API_KEY="..."
export BOARD_CHAT=your-chat-model
python app.py
```

In every mode the model may only propose one of the two whitelisted tools
with the original question copied verbatim; Python validates and executes,
and drafts are screened for citation IDs and new numbers. Cloud modes send
the question and retrieved facts to the provider; non-loopback endpoints
must be https and redirects are rejected. DeepSeek has no embeddings API,
so retrieval stays on local LSA + keywords in that mode.

## Knowledge import and Docker

`python import_notes.py rows.csv` previews reviewed rows (`.md`, `.csv`,
`.tsv`, `.json`; template in `data/import-template.csv`); add `--apply` to
write them into the catalog after schema validation.

```bash
docker compose up --build   # http://127.0.0.1:8765
```

Set `BOARD_ACCESS_TOKEN` to require an `X-Board-Token` header on `/api/*`
before exposing the service beyond your own machine.

## Layout

```text
app.py               FastAPI entry point
agent.py             Tool schema, guards and router
engine.py            Domain rules and calculations
vectors.py           Vector store and ranking
model_client.py      Model providers (local / DeepSeek / cloud)
local_model.py       Backward-compatible import shim
journal.py           SQLite event journal
evaluate.py          Regression and draft evaluation
data/                Synthetic source documents and catalog
tests/               Fixed evaluation fixtures
ui/                  Two live web views
scripts/             Corpus and replay generation
docs/                Architecture, media and documentation
.github/workflows/   CI configuration
```

## Scope

A local single-user prototype, not a deployed enterprise service. Optional shared-token auth exists for LAN/container use, but there are no user accounts, customer messaging, autonomous multi-step execution or production integrations. Topic recognition is domain-specific and may miss unfamiliar phrasing. All product specifications are fictional and must not be used for purchasing, engineering or construction.

MIT license for this public demonstration code and original documentation; dependencies retain their own licenses.

