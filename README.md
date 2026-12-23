# KrishiSense

KrishiSense is a local software prototype for comparing irrigation decisions across field zones. Choose a zone, change the available water and compare seven days of projected storage under different irrigation schedules. The sample works without an account or an internet connection once installed.

The model is uncalibrated. Results depend on the starting conditions you enter. Use the comparison for experiments only. No physical sensors or actuators are involved.

## Live deployment

Open the deployed dashboard from any device at [KrishiSense Live](https://krishi-sense-lj5w.onrender.com).

The application is hosted on Render from the `main` branch. The live service uses FastAPI, the built React client and a Render PostgreSQL database. The free web service may sleep after inactivity. The free PostgreSQL database is temporary and expires on January 22, 2027; upgrade it or replace it with a long-term database before then if the hosted application must continue operating.

## Try the prototype

1. Open [the dashboard](http://127.0.0.1:8000) once the server is running. Green Valley Farm, its map, starting values and weather are fictional examples.
2. Select Zone A and open **Run simulation**. Change the dose and custom day. Check the volume, final storage, drainage and unmet demand. **Export run** saves the inputs, zone geometry if present, weather and model output as JSON.
3. Choose **Get forecast** to send the farm coordinates to Open-Meteo. Check the source and dates before comparing. A failed request leaves the previous inputs visible with an error. Switching farms or reloading resets the weather to the sample.
   To replay a past week, choose its start date under **Historical week starting** and load the archive series. Historical weather is retrospective input. It does not represent what a farmer knew at the time.
4. Choose **Sign in** and **Create account** to save your own farm on this installation. Under **My farms**, select **Add farm**. Set the location, crop and model inputs for each zone. Enter area in hectares or select **Draw boundary** and click three or more corners. Saving calculates the polygon area. Use **Undo** or **Clear shape** to revise the boundary.

5. In the lab for a saved farm, save the run. Open **Records** and select the farm to review its revisions and saved comparisons. Each comparison keeps the zone, weather, model version, inputs and results from the time of saving. A later farm edit creates a new revision. Deleting the farm also deletes its records.
6. On **Overview**, select a mapped zone and use **Find and save observation**. Choose a UTC date to search the preceding 30 days. Use **Find earlier observation** to build a series. Under **Saved NDVI history**, compare the dated zone means and use **View map** to open a stored pixel map. Check usable coverage before comparing dates.

The interactive maps for saved farms request OpenStreetMap tiles for the visible area. The farm pin determines forecast location. The zone polygon determines the satellite footprint. Satellite requests and live weather require internet access.

Saved maps and history can reopen without requesting imagery again. The map uses the native Sentinel-2 grid, with 10 m pixels coloured by NDVI, grey for masked pixels and transparency beyond the zone. Each farm and boundary has its own series. Renaming a zone preserves the series. Redrawing it starts a different one, and restoring the original outline reopens its history. Deleting the farm also deletes its satellite records.

## Start on Windows

Use the project root. The prepared workspace already has a virtual environment, migrated database and built client. To restart, run `start.cmd`. The server listens only on the local machine. Press Ctrl+C in its console to stop it.

For a fresh checkout, use Python 3.12, Node.js 24 and npm. Run the following in PowerShell.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend-requirements.txt
npm ci --prefix frontend
npm run build --prefix frontend
.\start.cmd
```

If Python is available under a different name, use its executable for the first command. For macOS or Linux, substitute `.venv/bin/python` and run the Alembic and Uvicorn commands in the launcher directly. For frontend development, keep the API on port 8000 and run `npm run dev --prefix frontend` in another terminal. Vite proxies requests under /api. Build again to serve changes directly through FastAPI.

## Verify changes

```powershell
.\.venv\Scripts\python.exe -m pytest -q backend/tests
.\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini check
npm test --prefix frontend
npm run build --prefix frontend
.\.venv\Scripts\python.exe scripts/browser_test.py
.\.venv\Scripts\python.exe scripts/evaluate_public.py
```

The browser test needs installed Google Chrome. It migrates a temporary SQLite database, starts a loopback server on a free port, simulates unavailable weather and map tiles, and closes the server afterwards. Live provider access is a separate manual check.
The public-data evaluation script downloads research CSVs into the ignored `.qa` directory and reports an exploratory comparison for one plot. Its assumptions and limits are recorded in [the model documentation](docs/MODEL.md).

## API and storage

Open [the interactive API reference](http://127.0.0.1:8000/docs) or [the schema](http://127.0.0.1:8000/openapi.json) on the running server. The browser and API share an origin.

| Endpoint | Purpose |
| --- | --- |
| GET /api/health | Check that the initial schema is readable |
| POST /api/auth/register, /login, /logout and GET /api/auth/me | Create, use and end cookie sessions under /api/auth |
| GET or POST /api/farms | List the signed-in owner's farms in pages of up to 100 or create one |
| GET, PUT or DELETE /api/farms/{id} | Read, replace or remove a farm and its ordered zones |
| GET /api/weather | Fetch seven local days by latitude and longitude |
| GET /api/weather/history | Load seven dated days of retrospective weather |
| POST /api/simulate | Compare four choices and an unranked repeated-dose baseline |
| POST /api/evaluate | Compare the daily balance against independent water observations |
| GET /api/farms/{id}/revisions | Page through farm snapshots, newest first |
| POST or GET /api/farms/{id}/runs | Save an irrigation comparison or read earlier runs |
| GET /api/farms/{id}/zones/{index}/ndvi | Look up a dated Sentinel-2 observation for a saved polygon |
| POST /api/farms/{id}/zones/{index}/ndvi | Fetch and save a dated observation and pixel map |
| GET /api/farms/{id}/zones/{index}/ndvi/history | Read the current boundary's dated observations |
| GET /api/farms/{id}/zones/{index}/ndvi/history/{observation_id}/map | Serve an owner's saved PNG |

The default SQLite file is `krishisense.db`. Back it up before changing schemas. The local database contains private records, including password hashes. Do not commit it. Set `DATABASE_URL` in the process environment for both migrations and the server to use another database. The PostgreSQL driver uses the `postgresql+psycopg` URL scheme. Polygons use JSON coordinates with geodesic area calculation in Python. PostGIS and live PostgreSQL testing are pending.

## Operational limits

Use only on a trusted local machine. Sessions expire after seven days. Passwords use Argon2id and the server stores a digest of each session token. Login throttling is in memory per worker. Email ownership verification, recovery, distributed throttling, concurrency testing, production TLS and security review remain open. Configure `COOKIE_SECURE=true` with HTTPS and restrict `ALLOWED_HOSTS` before hosted testing. Keep database URLs and secrets out of Git. Limit request sizes and public weather traffic before exposing the service.

## Project records

- [Project scope and architecture](docs/PROJECT_CONTEXT.md) and [Word snapshot](docs/PROJECT_CONTEXT.docx)
- [Milestones and verification evidence](docs/CHECKPOINTS.md)
- [Model, units, limitations and sources](docs/MODEL.md)
- [Development roles](docs/AGENT_ROLES.md), [Git workflow](docs/GIT_WORKFLOW.md) and [project skill](.agents/skills/krishisense-development/SKILL.md)
- [Software-only decision](docs/decisions/0001-software-only.md) and [historical proposal](docs/ORIGINAL_SPEC.md)
