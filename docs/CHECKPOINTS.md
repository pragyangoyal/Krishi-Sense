# KrishiSense checkpoints

The checklist tracks exit criteria. Partial work remains unchecked. Review the evidence log before treating a feature as verified.

- [x] M0 • Preserve the original brief, software-only decision, project context, engineering skill and feature gates.
- [x] M1 • Start locally from a migrated database, build the client and execute automated checks.
- [x] M2 • Accounts and security — test registration, login, logout, ownership, session expiry and abuse controls.
- [ ] M2 • Farm management — save, reopen, edit and remove multiple farms with a history of changes.
- [x] M2 • Zoning — map, edit and validate polygons, compute area and compare independently configured zones.
- [ ] M3 • Weather — retrieve forecasts and history with location, attribution, freshness, uncertainty and visible failures.
- [ ] M4 • Virtual sensors — check water balance, temperature and soil parameters against real data.
- [ ] M4 • Stress assessment — calibrate zone warnings, evaluate labelled cases and explain uncertainty.
- [ ] M5 • Digital twin — reconcile stored zone states with dated observations and reproduce past runs.
- [x] M5 • Scenario comparison — compare delay, dose and waiting using identical weather and starting storage.
- [ ] M5 • Irrigation optimisation — compare with baseline and test dose and timing choices against independently measured outcomes.
- [ ] M5 • Explanations — expose inputs, model assumptions, reasons and uncertainty.
- [ ] M6 • Satellite health — process dated Sentinel-2 imagery with cloud masks and NDVI history by zone.
- [ ] M7 • Dashboard — navigate maps, weather, projections, interventions and historical layers on phones and desktops.
- [ ] M7 • Alerts — verify event generation, stale data handling, deduplication and notification history.
- [ ] M7 • Reports — export historical comparisons with units, timestamps, sources and model versions.
- [ ] M8 • Evaluation — report MAE and RMSE against withheld observations, classification metrics where labels exist, and baseline comparisons.
- [ ] M8 • Deployment readiness — measure PostgreSQL performance, verify backups, review security and test concurrency.
- [ ] M9 • Assistant — answer English and Hindi queries with farm-specific evidence and flag missing data.
- [ ] M9 • Low connectivity — show cached records with timestamps and reconcile edits when online.

## Evidence log

The local project started empty. The earlier chat bundle was unavailable. This repository reconstructs the foundation from the supplied specification and review.

### First local prototype

Tested on Windows with Python 3.12, Node 24, npm 11 and SQLite. Run commands from the repository root with the virtual environment active.

| Check | Result |
| --- | --- |
| Skill validator and Word review | The skill passed quick_validate.py. Both Word pages were inspected after rendering through Microsoft Word because LibreOffice was unavailable. |
| python -m alembic -c backend/alembic.ini upgrade head and check | SQLite migrated and the schema matched. Downgrade ran on a temporary database. PostgreSQL DDL compiled offline. |
| python -m pytest -q backend/tests | 55 passed. Starlette issued a deprecation warning for the httpx test client. The compiled dashboard now preserves API redirect and missing-route behavior. |
| npm test --prefix frontend | Both unit tests passed, covering date rollover and model input selection. |
| npm run build --prefix frontend | TypeScript and Vite production build passed. |
| python scripts/browser_test.py | Headless Chrome passed desktop and phone checks, including blocked weather and tile requests, simulation changes, JSON download, registration, polygon drawing, save and reload, second-zone edits, session transitions, repeated map navigation and removal. |
| Separate live forecast check | Open-Meteo returned seven daily inputs for the Ludhiana example. The API returned five comparison rows. The browser could load the forecast and return to sample weather. |

An initial map teardown error led to disabling animated fitting and stopping the map on cleanup. Repeated navigation then passed on fresh databases. A build-dependent routing failure led to serving static assets under /assets only and adding a regression test.

### Remaining work

Farm and zone settings persist. Edits replace the current version. The next increment should preserve dated revisions, forecast provenance and immutable simulation inputs and outputs. Add history views and test replay after a farm edit. The browser currently loads every farm page for the account. Profile this before scaling to large portfolios.

Weather history, forecast uncertainty, satellite layers, alerts and independent field evaluation remain open. The current model cannot infer soil parameters from crop names, diagnose stress or establish savings. The map illustration only represents the sample farm. Actual boundaries are user drawn. The browser test deliberately blocks remote tiles and verifies the fallback. Shared deployment requires separate reviews and a live database benchmark.
