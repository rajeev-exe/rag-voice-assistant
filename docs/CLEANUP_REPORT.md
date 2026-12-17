# V7 Cleanup Report

## Method

- Python: `pipx run vulture` over `axiom`, `run.py`, `app.py`, `legacy_app.py`,
  `build_index.py`, `tests`, `eval`, and `components`.
- Frontend files/exports: `npx --yes knip`.
- npm packages: `npx --yes depcheck`.
- Import/dynamic-use review included `run.py`, backend entry points, FastAPI
  routes, `frontend/src/main.tsx`, tests, Streamlit entry points and public
  frontend assets.

## Candidate list

| Path | Reason it looks unused | Confidence | Decision |
|---|---|---|---|
| `frontend/public/pcm.js` | Knip reported it as an unused file. | Low (false positive) | Keep. `frontend/src/speech.ts` loads `/pcm.js` through `AudioWorklet.addModule`, and Vite copies it to `frontend/dist/pcm.js`. |
| FastAPI functions reported by project-scope vulture | Static vulture cannot recognize decorator-registered routes. | Low | Keep. Examples include routes on `axiom/platform_api.py` such as `compare`, `evaluation`, `health`, `chat_stream`, and `chat`. |
| Streamlit/component attributes reported by vulture | Dynamic Streamlit session/component attributes are not reliably resolved by static analysis. | Low | Keep. |
| `axiom/structured.py` SQLite `database`/`trigger` variables | Vulture reports locals at 100% confidence in readonly SQL setup. | Medium but not file/function proof | Keep pending focused use review; no proven-unused file or safe standalone deletion was identified. |
| `axiom/vector_store.py::VectorStore` and methods | Vulture reports protocol/method candidates. | Low | Keep: protocol and adapter are used by session search and provide the replacement boundary. |

## Proven unused

No first-party file or package was proven unused with sufficient evidence.
Accordingly, no `git rm` deletion was performed. This avoids deleting active
fallback entry points, tested Streamlit components, dynamic FastAPI routes, or
a public AudioWorklet module based on static-analysis false positives.

Protected files and directories were not removed.

## Baseline measurements captured before cleanup

- `frontend/dist`: 435,102 bytes (sum 435,102 bytes via `du -sb`)
- `frontend/node_modules`: 57,105,244 bytes
- Main JS: `frontend/dist/assets/index-BnTfnRyd.js`, 424,346 bytes
- CSS: `frontend/dist/assets/index-DJL__Gz7.css`, 7,771 bytes
- Reader: `frontend/dist/assets/Reader-DRm_TOGT.js`, 1,657 bytes

## Verification

Run the Python test suite and frontend build after cleanup review. With no
deletions, the expected bundle/node_modules values should remain unchanged.
