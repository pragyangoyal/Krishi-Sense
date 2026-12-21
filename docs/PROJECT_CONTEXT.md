# KrishiSense project context

Team CTRL Z is developing a software prototype that helps a grower compare irrigation choices across zones of a field. Its central question is how much water might remain if the grower waits, irrigates now or changes the timing. Model outputs are for exploration only. Field validation is still required before anyone can rely on them for irrigation.

## Scope and decisions

The Project Understanding Review supersedes the hardware sections of ORIGINAL_SPEC.md. Build with user inputs, simulations, weather services and eventually satellite observations. Exclude physical devices and pump control. Disease diagnosis, nutrients, yield, drone imagery, climate risk and economic optimisation belong to future research.

The first usable workflow starts with a named farm, a location and one or more zones. A grower describes each crop, stage and soil, supplies initial root-zone storage and capacity, and chooses a weather series. The digital twin compares a week of daily balances at the same starting state. Show how much irrigation each choice uses, how much demand remains unmet and which assumptions drive the ranking. A sample farm must work without accounts or external data. Keep demo values separate from saved farms.

## How the parts fit together

Use a React and TypeScript dashboard and Leaflet for map input. A single FastAPI service provides OpenAPI contracts, access control, persistence, forecast retrieval and a stateless numerical model. Keep numerical functions independent of HTTP and database state so tests can reproduce any run. Keep secrets on the server. Use cookie sessions, owner filters on every farm operation and server-side validation of coordinates, geometry and units.

Use SQLAlchemy with Alembic migrations. Start with SQLite for one local installation. Exercise the PostgreSQL path under load before shared deployment. Adopt PostGIS when spatial querying calls for it. The initial relationships are users to sessions, users to farms and farms to zones. A zone stores its crop and soil metadata, area, optional polygon and model inputs. Plan separate timestamped series for observations, weather issue times and model runs with immutable input snapshots. Index by owner and time or zone and time according to measured query patterns.

## Data and scientific limits

Use hectares for area, millimetres for water depth, cubic metres for volume and longitude then latitude for boundary vertices. A percentage describes the share of the assumed available storage capacity. A crop coefficient converts reference evapotranspiration into potential demand. Document each assumption, unit and version. Never silently replace missing observations with zeroes. Keep measured, forecast, estimated and sample data distinguishable throughout the interface.

Start with deterministic calculations and a simple baseline. Check conservation, dry and saturated boundaries, rainfall timing and zero irrigation. Then compare predictions with independent, time-aligned observations across sites and seasons. Report sample size, missingness and error by horizon. Use changes in vegetation indices as screening signals only. Record source, cloud mask and acquisition time. Claims of accuracy, water savings, scientific novelty and scalability require evidence.

## Delivery sequence

Start with local setup and repeatable tests. Add identity, field records and spatial editing. Connect forecasts and test failure paths. Integrate the water balance and scenario comparison before adding satellite signals. Next add history, alerts and reports. Gate broader rollout on data quality, security review, independent validation and load tests. Defer multilingual answers and offline sync until underlying records can be cited and reconciled.

See CHECKPOINTS.md for the acceptance criteria and live status of each feature. The Word file is a planning snapshot. Update this Markdown file when decisions change.
