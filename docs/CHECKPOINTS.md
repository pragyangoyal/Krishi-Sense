# KrishiSense checkpoints

The checklist tracks exit criteria. Partial work remains unchecked. Review the evidence log before treating a feature as verified.

- [x] M0 • Preserve the original brief, software-only decision, project context, engineering skill and feature gates.
- [x] M1 • Start locally from a migrated database, build the client and execute automated checks.
- [x] M2 • Accounts and security — test registration, login, logout, ownership, session expiry and abuse controls.
- [x] M2 • Farm management — save, reopen, edit and remove multiple farms with a history of changes.
- [x] M2 • Zoning — map, edit and validate polygons, compute area and compare independently configured zones.
- [ ] M3 • Weather — retrieve forecasts and history with location, attribution, freshness, uncertainty and visible failures.
- [x] M3 • Historical weather replay — load a dated seven-day Open-Meteo archive series with explicit provenance.
- [ ] M4 • Virtual sensors — check water balance, temperature and soil parameters against real data.
- [ ] M4 • Stress assessment — calibrate zone warnings, evaluate labelled cases and explain uncertainty.
- [ ] M5 • Digital twin — reconcile stored zone states with dated observations and reproduce past runs.
- [x] M5 • Scenario comparison — compare delay, dose and waiting using identical weather and starting storage.
- [x] M5 • Saved runs — review immutable inputs, model output and the original zone after a farm edit.
- [ ] M5 • Irrigation optimisation — compare with baseline and test dose and timing choices against independently measured outcomes.
- [ ] M5 • Explanations — expose inputs, model assumptions, reasons and uncertainty.
- [x] M6 • Zone NDVI lookup — retrieve dated Sentinel-2 reflectance and classification bands, compute a masked zone mean and browse earlier acquisitions.
- [x] M6 • Saved NDVI maps — display masked pixel maps, retain zone observations and compare saved means across acquisitions.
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

### Open items at the first prototype checkpoint

Farm and zone settings persist. Edits replace the current version. The next increment should preserve dated revisions, forecast provenance and immutable simulation inputs and outputs. Add history views and test replay after a farm edit. The browser currently loads every farm page for the account. Profile this before scaling to large portfolios.

Weather history, forecast uncertainty, satellite layers, alerts and independent field evaluation remain open. The current model cannot infer soil parameters from crop names, diagnose stress or establish savings. The map illustration only represents the sample farm. Actual boundaries are user drawn. The browser test deliberately blocks remote tiles and verifies the fallback. Shared deployment requires separate reviews and a live database benchmark.

### Farm records and Sentinel-2 milestone

Farm creation and edits now write a dated snapshot in the same transaction as the farm change. Migration d2832474f933 records the current state of existing farms as imported at migration time. Earlier edits cannot be reconstructed. Saved runs include the selected zone, a revision reference, seven weather inputs with client-reported provenance, irrigation choices and the server-computed model result. Repeating a successful save with the same request identifier returns the original run. Farm deletion removes the associated history.

The satellite reader searches Earth Search for up to 20 recent scenes in a 30-day window. It selects the first footprint that covers the zone and reads bounded red, near-infrared and scene classification windows. It applies each reflectance band's scale and offset, retains SCL classes 4, 5 and 6 using nearest-neighbour sampling, excludes invalid reflectance and reports usable pixels alongside the mean NDVI. A wholly masked scene has no mean. Historical lookups use the current saved boundary. Online lookup availability depends on the catalogue and imagery host. [Earth Search collection information](https://github.com/Element84/earth-search)

| Check | Observed result |
| --- | --- |
| Backend suite | 58 tests passed, with one existing Starlette test-client deprecation warning. Coverage includes upgrading an existing SQLite farm, replay after an edit, duplicate saves, account isolation, deletion and a masked NDVI calculation. |
| Frontend | Both unit tests passed. The production build completed. Chrome saved and reopened a simulation, reviewed a pre-edit farm record, and exercised the satellite controls against a fixture. |
| Live imagery | A sample rectangle from (75.850, 30.900) to (75.852, 30.902) returned scene S2B_T43REQ_20250327T054910_L2A on March 27, 2025. Mean NDVI was 0.332617 across 418 usable pixels. This validates retrieval and processing for that scene. |

### Saved zone maps and trends

Migration 71d943614cd0 adds owner-scoped satellite history. A successful lookup saves the native-grid PNG, scene provenance, projection, pixel spacing, acquisition timestamp, mean and usable coverage. One scene is stored per farm and footprint. Identical footprints retain history after a rename or reorder. An edited footprint has its own series. Farm deletion cascades to its images and history. Earlier summary-only lookups were transient and cannot be backfilled from the local database.

The dashboard plots saved means by acquisition time, paginates the observations and reopens their maps from local storage. Grey denotes masked pixels and transparency denotes pixels outside the zone. The chart omits acquisitions without a usable mean while the table retains them. The map uses the satellite grid without basemap alignment. Lookups are user initiated.

| Check | Observed result |
| --- | --- |
| SQLite upgrade and schema check | Backed up the local database, upgraded to 71d943614cd0 and confirmed the schema matches. |
| Backend | 60 tests passed. New coverage checks palette classes and masks, duplicate scenes, acquisition ordering, pagination, owner access, footprint changes and deletion. Rasterio warns that PNG previews lack embedded georeferencing. The record stores the grid information separately. |
| Frontend and browser | Both unit tests and the production build passed. Headless Chrome used two fixture acquisitions through the real save and read routes. It displayed both trend points and decoded the saved map after reload. |
| Live imagery | The Ludhiana sample returned a 20 × 24 pixel PNG on the native 10 m grid. Its March 27, 2025 scene returned a mean NDVI of 0.332617 across 418 usable pixels. |

### Historical replay and model evaluation

The dashboard can load a dated seven-day historical weather series and use it in the same scenario engine. The archive series is identified separately from a forecast. The evaluation API accepts up to 366 consecutive days of rain, reference evapotranspiration, recorded irrigation and optional independent end-of-day root-zone storage. It reports signed errors, MAE and RMSE only for dates with observations. The evaluation shares the daily balance calculation with scenario simulation.

An exploratory check used [SWIM2 public field data](https://github.com/MaritHendrickx/SWIM2) for plot C58157 in 2023. It ran 86 daily balances and compared four later gravimetric 0–30 cm observations. With assumed Kc 1, bulk density 1.44 g/cm³, a volumetric wilting point of 0.08 and field capacity of 0.34, MAE was 7.09 mm and RMSE 7.61 mm. Empty entries in the sparse irrigation event table were interpreted as days without recorded irrigation. This is an illustrative retrospective check with few observations, assumed parameters and no withheld site. It does not establish predictive accuracy or irrigation savings. The raw research files were inspected in the ignored QA directory. The mapping script is scripts/evaluate_public.py.

The backend suite passed 62 tests. Frontend unit tests and the production build passed. A live archive request for March 1–7, 2025 returned all seven dates and required units. Live PostgreSQL and concurrent load tests are still needed before a scalability claim.
