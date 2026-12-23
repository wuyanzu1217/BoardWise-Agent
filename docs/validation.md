# Public release validation / 发布前检查

Local validation scope: a clean extracted working directory, Python 3.12.16 with preinstalled dependencies (FastAPI 0.141.1, Uvicorn 0.52.1, Pydantic 2.13.4, NumPy 2.3.5, httpx 0.28.1). No new dependency download was verified; CI provisions dependencies after a push.

| Check | Result / scope |
| --- | --- |
| Source trace | 42 fictional records; each reference points to one of three included original Markdown samples |
| Fixed business regression | 46/46 |
| Vector top-3 hit (at least one expected reference) | 37/41 |
| Curated answer-point checks | 10/10 |
| Unit and HTTP contract tests | 11/11 |
| Local model protocol | Tested with stubs, including modified arguments, invalid tool and timeouts |
| App and report | HTTP endpoints verified; JS syntax and selected interactions checked in a Node DOM stub |
| Public replay | Generated from actual offline API requests; scripted case switching checked |
| Video | Six actual API result cards, 1280×720, 60 seconds, H.264, silent |
| CI | YAML configuration included; actual hosted CI still pending |
| Private data | Corpus rewritten; checked for former source titles, product names, personal markers and common secret patterns; no source documents or runtime DB in deliverable |

Not verified: fresh internet package installation, browser visual screenshot or Mac/Windows execution on a physical user's machine, GitHub hosted runner, real LLM/embedding service, production accuracy, authenticity or safety of product specifications. The included graphics are trace visualizations, not UI screenshots. The optional capture script can generate browser screenshots when Chromium is installed.

Four vector top-3 misses are preserved in the replay report; exact final state/reference regression still passes because blended scores and domain rules evaluate the full catalog. This fixture is not a blind test. Review data and external publication rights before public upload.

