# KRISHISENSE 2.0
## AI-Powered Predictive Farm Intelligence and Agricultural Digital Twin

**Project Category:** Precision Agriculture | Artificial Intelligence | Internet of Things | Digital Twin | Smart Farming

**Team Name:** CTRL Z

**Project Status:** Proposed / Under Development

**Project Vision:** Transform traditional farm monitoring into predictive, zone-specific agricultural decision-making.

---

# 1. PROJECT OVERVIEW

## 1.1 Project Name

**KrishiSense 2.0**

## 1.2 Project Title

**KrishiSense: An AI-Powered Predictive Farm Intelligence and Digital Twin System for Precision Agriculture**

## 1.3 Project Idea

KrishiSense is an intelligent precision-agriculture platform designed to monitor, analyse, predict and optimise agricultural conditions at the individual field-zone level.

Traditional farming practices often treat an entire agricultural field as a single unit. However, different areas of the same field may have different soil properties, moisture levels, temperatures, crop conditions and water requirements.

Applying the same irrigation or agricultural treatment across the entire field can result in:
- Excessive water consumption.
- Under-irrigation in certain areas.
- Uneven crop development.
- Delayed identification of crop stress.
- Inefficient use of agricultural resources.

KrishiSense addresses this problem by dividing a farm into multiple geographical management zones and analysing each zone independently.

The platform combines:
1. Ground-level IoT sensor measurements.
2. Satellite-based vegetation monitoring.
3. Weather information.
4. Machine learning and predictive analytics.
5. Soil-water modelling.
6. Agricultural decision-support algorithms.

Its central component is an **Agricultural Digital Twin**: a virtual representation of the farm that is continuously updated using available real-world data.

The digital twin allows users to understand current field conditions, estimate future conditions and simulate agricultural interventions before applying them in the physical field.

For example, a farmer can compare:
- Irrigating a zone immediately.
- Waiting 24–48 hours.
- Irrigating with a smaller quantity of water.
- Delaying irrigation because rainfall is expected.

The system estimates the possible outcomes and provides an explainable recommendation.

**Core philosophy:**

Move from monitoring what is happening in a farm to predicting what may happen and determining what action should be taken.

---

# 2. PROBLEM STATEMENT

Agricultural fields are spatially heterogeneous. Soil moisture, water retention, nutrient availability, crop growth and environmental conditions can vary significantly within the same farm.

Conventional irrigation practices often depend on fixed schedules, visual inspection or individual sensor thresholds.

Existing precision-agriculture technologies provide useful capabilities such as:
- Soil monitoring.
- Satellite-based crop monitoring.
- Irrigation alerts.
- Agricultural dashboards.
- Variable-rate resource management.

However, there is an opportunity to improve the integration of these technologies into a unified predictive decision-support system.

The proposed system addresses the following research problem:

**Can a zone-specific agricultural digital twin, combining ground sensor measurements, satellite observations, weather information and predictive models, improve irrigation decisions and resource efficiency compared with conventional threshold-based irrigation methods?**

The project will initially concentrate on irrigation and water-related crop stress rather than attempting to solve every agricultural problem.

---

# 3. PROJECT OBJECTIVES

The main objectives are:

1. Divide a farm into independently manageable geographical zones.
2. Collect soil and environmental measurements using IoT devices.
3. Integrate satellite-based vegetation information.
4. Analyse weather conditions and rainfall forecasts.
5. Estimate current and future soil-water conditions.
6. Detect zones that may experience water stress.
7. Develop an intelligent irrigation recommendation engine.
8. Create a digital twin capable of simulating irrigation interventions.
9. Explain the reasoning behind each recommendation.
10. Evaluate the system against conventional irrigation approaches.
11. Design an interface that can eventually support farmers in low-connectivity environments.

---

# 4. CORE PROJECT FEATURES

The following is the proposed complete feature specification. Features are divided into implementation priorities so that development remains realistic.

## MODULE 1: SMART FIELD MONITORING SYSTEM

**Priority: MUST HAVE**

### Purpose

Collect real-world information about the agricultural field.

### Hardware

- ESP32 microcontroller.
- Capacitive soil-moisture sensor.
- DHT22 temperature and humidity sensor.
- DS18B20 soil-temperature sensor.
- Optional additional moisture probes for different soil depths.

### Functionalities

- Collect soil-moisture readings.
- Measure ambient temperature and humidity.
- Measure soil temperature.
- Record readings with timestamps.
- Associate sensor readings with a particular field zone.
- Send readings to the backend.
- Display current and historical measurements.
- Identify missing, abnormal or potentially faulty readings.

### Important engineering requirement

Sensors must be calibrated before their measurements are interpreted as actual soil-moisture percentages.

The DHT22 measures ambient temperature and humidity, not soil moisture.

Low-cost NPK sensors should not be used to generate confident fertiliser recommendations without appropriate calibration and validation.

---

## MODULE 2: GEOGRAPHICAL FIELD ZONING

**Priority: MUST HAVE**

### Purpose

Represent an agricultural field as multiple independent management zones.

### Functionalities

- Create a farm profile.
- Define field boundaries.
- Divide the field into multiple zones.
- Assign sensors to individual zones.
- Store the geographical coordinates of zones.
- Display zones on an interactive map.
- Show zone-specific sensor measurements.
- Show historical information for each zone.

### Example

A demonstration farm can be divided into five zones:

- Zone A
- Zone B
- Zone C
- Zone D
- Zone E

Each zone will have its own soil-water information, environmental conditions, predictions and irrigation recommendations.

Initial demonstration data may be simulated, but the interface must clearly distinguish simulated data from actual sensor measurements.

---

## MODULE 3: SATELLITE-BASED CROP HEALTH MONITORING

**Priority: MUST HAVE / CORE INTELLIGENCE**

### Purpose

Use satellite observations to understand vegetation conditions across different field zones.

### Data source

Sentinel-2 satellite imagery through Copernicus services or Google Earth Engine.

### Main vegetation index

NDVI (Normalised Difference Vegetation Index).

Formula:

NDVI = (NIR - RED) / (NIR + RED)

Where:
- NIR represents near-infrared reflectance.
- RED represents red-band reflectance.

### Functionalities

- Retrieve available satellite imagery.
- Calculate NDVI.
- Generate vegetation-health maps.
- Compare NDVI values between zones.
- Analyse changes over time.
- Identify zones showing unusual vegetation trends.
- Display satellite information as a field-map overlay.

### Important limitations

Satellite observations are not continuous real-time measurements.

Cloud cover, image availability, spatial resolution and revisit timing affect the quality of observations.

NDVI is an indicator of vegetation conditions. It cannot independently diagnose a particular disease or nutrient deficiency.

---

## MODULE 4: MULTIMODAL CROP-STRESS EARLY WARNING

**Priority: CORE INTELLIGENCE**

### Purpose

Identify agricultural zones that may be moving towards water stress before serious visible damage occurs.

### Input data

- Soil-moisture measurements.
- Soil temperature.
- Ambient temperature.
- Humidity.
- Weather forecasts.
- Rainfall information.
- NDVI trends.
- Crop stage.
- Soil characteristics.

### Processing

The system analyses the available data to estimate crop-stress risk.

Possible approaches:
- Rule-based baseline.
- XGBoost.
- Random Forest.
- Time-series models if sufficient data is available.

### Output

Each zone receives a risk assessment:

- Low risk.
- Moderate risk.
- High risk.

The platform should also explain why a particular zone has been flagged.

Example:

"Zone C has been flagged because its measured soil moisture has decreased, temperatures are elevated and significant rainfall is not forecast."

### Important requirement

Do not claim that the system can predict crop stress 24–72 hours in advance until this capability has been validated experimentally.

---

## MODULE 5: PREDICTIVE IRRIGATION OPTIMISATION

**Priority: MUST HAVE**

### Purpose

Determine when and how much water each agricultural zone may require.

### Inputs

- Current soil moisture.
- Soil type.
- Crop type.
- Crop growth stage.
- Weather forecast.
- Expected rainfall.
- Estimated crop water demand.
- Historical sensor measurements.

### Functionalities

- Estimate future soil moisture.
- Estimate irrigation requirements.
- Identify zones requiring attention.
- Recommend irrigation timing.
- Estimate irrigation quantity.
- Consider expected rainfall.
- Compare recommendations against fixed-threshold irrigation.

### Expected output

An example recommendation:

"Zone B may require irrigation within the next 24 hours. Current soil moisture is below its calibrated target range, and no significant rainfall is expected."

The target moisture range must be crop- and soil-specific. It should not be a universal hardcoded value.

---

## MODULE 6: AGRICULTURAL DIGITAL TWIN

**Priority: HIGHEST — FLAGSHIP FEATURE**

### Purpose

Develop a virtual representation of the physical agricultural field.

This is the central intelligence component of KrishiSense.

### What is a digital twin?

A digital twin is a dynamic virtual representation of a real-world system that is updated using real-world measurements and a model of how that system behaves.

For KrishiSense, the digital twin represents:
- Soil-water conditions.
- Field zones.
- Crop-water requirements.
- Environmental conditions.
- Irrigation interventions.
- Predicted future conditions.

### Functionalities

1. Represent the field digitally.
2. Synchronise the model with available sensor observations.
3. Maintain a separate model state for every zone.
4. Estimate water availability in the soil.
5. Predict future soil-moisture conditions.
6. Simulate different irrigation interventions.
7. Compare possible outcomes.
8. Present predictions through graphs and field maps.

### Example simulation

A farmer selects Zone B.

The current model estimates its soil-water condition.

The farmer can simulate:

**Scenario A:** Irrigate immediately with 10 mm of water.

**Scenario B:** Irrigate after 24 hours.

**Scenario C:** Wait for expected rainfall.

The digital twin estimates how soil moisture may evolve under each scenario.

The system compares the scenarios and presents a recommendation.

### Initial modelling approach

Start with a simplified soil-water balance or bucket model.

A conceptual water balance is:

Change in soil-water storage = Rainfall + Irrigation - Evapotranspiration - Runoff - Deep drainage.

The model should be parameterised using soil properties and calibrated against available sensor observations.

More advanced soil-water equations can be explored later if the team has sufficient data and implementation time.

### Essential distinction

A digital twin is not simply a 3D field visualisation or dashboard.

It must have:
- A connection to real-world data.
- A dynamic model of the field.
- A state that updates over time.
- The ability to simulate interventions.
- Validation against observations.

---

## MODULE 7: WHAT-IF DECISION ENGINE

**Priority: MUST HAVE WITH DIGITAL TWIN**

### Purpose

Allow users to compare alternative farming decisions before taking action.

### Possible scenarios

- Irrigate now versus wait.
- Apply different irrigation quantities.
- Compare irrigation under different rainfall forecasts.
- Compare water distribution between zones.
- Examine the effect of different irrigation schedules.

### Output

- Predicted soil-moisture trends.
- Estimated water usage.
- Comparison of scenarios.
- Suggested action.
- Explanation of recommendation.
- Confidence or uncertainty information where supported by the model.

This module is intended to make KrishiSense a decision-support system rather than just a monitoring application.

---

## MODULE 8: EXPLAINABLE FARMER DASHBOARD

**Priority: MUST HAVE**

### Technology

React + Leaflet.

### Main dashboard sections

1. Overall farm overview.
2. Interactive geographical field map.
3. Zone-wise monitoring.
4. Soil-moisture trends.
5. Environmental information.
6. Satellite vegetation maps.
7. Crop-stress warnings.
8. Irrigation recommendations.
9. Digital twin simulation.
10. Historical reports.

### Example zone card

Zone B:

- Current moisture: illustrative 21%.
- Temperature: illustrative 30°C.
- Stress risk: Moderate.
- Expected rainfall: Illustrative forecast.
- Recommended action: Recheck moisture and evaluate irrigation requirement.

All sample values must be clearly labelled as illustrative until connected to real measurements.

---

## MODULE 9: MULTILINGUAL FARMER ASSISTANT

**Priority: SHOULD HAVE**

### Purpose

Allow farmers to ask questions about their own farm data.

### Functionalities

- Hindi and English text interaction.
- Optional Punjabi support.
- Explain irrigation recommendations.
- Answer questions about individual zones.
- Explain historical trends.
- Summarise field conditions.
- Explain digital-twin simulations.

### Example

Farmer:

"Zone C mein paani dena chahiye?"

Assistant:

"Zone C ki current moisture reading aur weather forecast ke according irrigation ki zaroorat ho sakti hai. Aaj rainfall ki possibility kam hai. Please check the latest sensor reading before taking action."

### Implementation

Use an LLM with retrieval or structured tool access to actual KrishiSense farm data.

The assistant must not invent sensor readings, weather information or agricultural recommendations.

It should communicate uncertainty and distinguish model estimates from actual measurements.

---

## MODULE 10: OFFLINE AND LOW-CONNECTIVITY SUPPORT

**Priority: SHOULD HAVE**

### Functionalities

- Cache sensor data locally.
- Store readings when internet connectivity is unavailable.
- Synchronise data when connectivity returns.
- Display the last successful sensor update.
- Support lightweight notifications.
- Explore LoRa communication for field sensor nodes.

This module is important for practical agricultural deployment.

---

# 5. FEATURES TO KEEP FOR FUTURE VERSIONS

These should not delay the core project.

### A. AI Crop Disease Detection

Allow users to upload leaf images.

Use a computer-vision model to classify possible diseases.

Possible technology:
- PyTorch.
- CNN.
- Transfer learning.
- MobileNet or EfficientNet.

This should be a separate, validated extension. A leaf classifier does not automatically identify the cause of field-level stress.

### B. Precision Nutrient Advisory

Provide crop- and soil-specific nutrient guidance using validated soil-test information and agricultural reference data.

Do not depend on uncalibrated low-cost NPK sensor readings.

### C. Drone Integration

Allow drone imagery to be uploaded and processed for higher-resolution field monitoring.

### D. Automated Irrigation

Integrate pumps and valves to execute irrigation recommendations.

Initially, keep irrigation decisions under human control.

### E. Climate-Risk Analytics

Explore heat, drought, waterlogging and unusual weather risk.

---

# 6. PROPOSED SYSTEM ARCHITECTURE

The complete system will follow this data flow:

**DATA COLLECTION**

ESP32 sensor nodes  
+ Soil-moisture sensors  
+ Soil-temperature sensors  
+ Environmental sensors  
+ Satellite imagery  
+ Weather APIs  
+ Farmer inputs

↓

**DATA PROCESSING AND STORAGE**

Python FastAPI backend  
+ Sensor validation  
+ Calibration  
+ PostgreSQL  
+ PostGIS  
+ Historical time-series storage

↓

**INTELLIGENCE ENGINE**

1. Irrigation prediction model.
2. Crop-stress assessment.
3. Satellite vegetation analysis.
4. Soil-water balance model.
5. Agricultural Digital Twin.
6. What-if simulation engine.
7. Explainable recommendation engine.

↓

**DECISION SUPPORT**

- Zone-specific alerts.
- Irrigation recommendations.
- Future soil-water estimates.
- Scenario comparisons.
- Crop-stress warnings.

↓

**USER INTERFACE**

React web application  
+ Leaflet field map  
+ Dashboard  
+ Digital twin visualisation  
+ Multilingual assistant  
+ Historical reports

---

# 7. COMPLETE TECHNOLOGY STACK

## Hardware

| Component | Purpose |
|---|---|
| ESP32 | Sensor-node controller |
| Capacitive soil-moisture sensor | Soil moisture |
| DS18B20 | Soil temperature |
| DHT22 | Ambient temperature and humidity |
| Additional probes | Multi-depth measurements |
| LoRa modules | Long-range communication, if required |
| Power supply / battery | Device operation |

## Backend

- Python 3.
- FastAPI.
- Pydantic.
- SQLAlchemy.
- REST APIs.
- Background processing where necessary.

## Database

- PostgreSQL.
- PostGIS.
- Time-series tables.
- Geographical field and zone records.

## Frontend

- React.
- JavaScript or TypeScript.
- Leaflet.js.
- Chart.js or Recharts.
- CSS / Tailwind CSS or Bootstrap.

## Machine Learning

- Python.
- Scikit-learn.
- XGBoost.
- Pandas.
- NumPy.
- Matplotlib.

Possible future models:
- LSTM or other time-series architectures.
- PyTorch for computer vision.
- TensorFlow Lite for suitable edge inference.

## Satellite and Geospatial Processing

- Sentinel-2.
- Copernicus Data Space.
- Google Earth Engine.
- NDVI / EVI.
- Rasterio and GeoPandas where needed.

## Digital Twin

- Python soil-water balance model.
- Zone-level simulation engine.
- Model calibration.
- Scenario comparison.
- Prediction visualisation.

## Deployment and Development

- Git and GitHub.
- VS Code.
- Codex.
- Docker.
- Environment variables.
- Cloud deployment for backend and database.

---

# 8. DATABASE DESIGN

The initial database should support the following entities.

### 1. Users

- user_id
- name
- email
- password_hash
- preferred_language
- created_at

### 2. Farms

- farm_id
- owner_id
- farm_name
- location
- boundary_geometry
- area
- crop_type

### 3. Zones

- zone_id
- farm_id
- zone_name
- geometry
- soil_type
- crop_type
- crop_stage

### 4. Sensors

- sensor_id
- zone_id
- sensor_type
- installation_depth
- status
- last_seen

### 5. Sensor Readings

- reading_id
- sensor_id
- timestamp
- moisture
- soil_temperature
- ambient_temperature
- humidity

### 6. Satellite Observations

- observation_id
- farm_id
- zone_id
- acquisition_date
- ndvi
- evi
- data_quality

### 7. Weather Observations

- weather_id
- farm_id
- timestamp
- temperature
- humidity
- rainfall
- forecast_data

### 8. Predictions

- prediction_id
- zone_id
- prediction_time
- predicted_moisture
- stress_risk
- model_version
- confidence_or_uncertainty

### 9. Irrigation Recommendations

- recommendation_id
- zone_id
- recommended_time
- estimated_water_quantity
- reason
- status

### 10. Digital Twin Simulations

- simulation_id
- zone_id
- scenario_type
- irrigation_quantity
- simulation_start
- predicted_results
- created_at

The database should be designed with appropriate relationships, indexes, validation and timestamps.

---

# 9. DEVELOPMENT ROADMAP

The project should be developed incrementally. The first objective is a working, reliable foundation, not a huge number of unfinished features.

## PHASE 0: RESEARCH AND PLANNING

**Weeks 1–2**

Tasks:

- Finalise crop and demonstration-field assumptions.
- Define the field-zone structure.
- Study soil-water balance modelling.
- Understand sensor calibration.
- Finalise database architecture.
- Define API structure.
- Establish GitHub repository.
- Create project documentation.

Deliverable:

A documented architecture and a working development environment.

## PHASE 1: SOFTWARE FOUNDATION

**Weeks 2–4**

Tasks:

- Create backend using FastAPI.
- Configure PostgreSQL and PostGIS.
- Create farm and zone database tables.
- Build frontend using React.
- Create dashboard layout.
- Implement field map.
- Add manual sensor-data entry.
- Display zone-wise readings.

Deliverable:

A working web application with field zones and sample data.

## PHASE 2: HARDWARE INTEGRATION

**Weeks 4–6**

Tasks:

- Configure ESP32.
- Connect soil-moisture sensor.
- Connect DHT22.
- Connect DS18B20.
- Read sensor measurements.
- Calibrate moisture sensor.
- Send measurements through Wi-Fi.
- Create sensor-ingestion API.
- Store readings in PostgreSQL.
- Display live or recently received readings.

Deliverable:

At least one functioning physical sensor node connected to the dashboard.

## PHASE 3: SATELLITE DATA INTEGRATION

**Weeks 6–8**

Tasks:

- Access Sentinel-2 data.
- Identify field boundaries.
- Process suitable satellite imagery.
- Calculate NDVI.
- Associate observations with zones.
- Display vegetation information on the map.
- Handle cloud and data-quality limitations.

Deliverable:

A satellite-based field-monitoring module.

## PHASE 4: PREDICTIVE INTELLIGENCE

**Weeks 8–10**

Tasks:

- Build a baseline threshold-based irrigation model.
- Create a dataset from actual or clearly labelled simulated data.
- Implement an initial irrigation prediction model.
- Evaluate model performance.
- Implement zone-level crop-stress assessment.
- Display risk and recommendation explanations.

Deliverable:

A working predictive irrigation and stress-assessment engine.

## PHASE 5: AGRICULTURAL DIGITAL TWIN

**Weeks 10–12**

Tasks:

- Implement a soil-water balance model.
- Define parameters for soil and crop conditions.
- Update model state using available sensor readings.
- Estimate future moisture.
- Implement irrigation simulation.
- Compare alternative scenarios.
- Display predicted moisture curves.
- Compare predictions against observations where possible.

Deliverable:

A working digital twin with an interactive what-if simulator.

## PHASE 6: INTEGRATION AND USER EXPERIENCE

**Weeks 12–14**

Tasks:

- Integrate all core modules.
- Improve dashboard design.
- Add zone alerts.
- Add recommendation explanations.
- Add historical graphs.
- Implement basic multilingual assistant if time permits.
- Improve error handling and data-quality indicators.

Deliverable:

An integrated KrishiSense application.

## PHASE 7: VALIDATION AND FINAL DEMONSTRATION

**Weeks 14–16**

Tasks:

- Test sensor accuracy.
- Test missing and abnormal data.
- Evaluate soil-moisture prediction.
- Compare irrigation model with a simple baseline.
- Conduct ablation experiments if data permits.
- Test digital-twin simulations.
- Record demonstration.
- Prepare technical documentation.
- Prepare presentation and research report.

Deliverable:

A tested prototype, documented results and final demonstration.

---

# 10. RESEARCH AND VALIDATION PLAN

KrishiSense must demonstrate that its methods work, rather than relying only on an attractive dashboard.

## Research question

Can a zone-specific digital-twin decision-support system improve irrigation decisions and water-use efficiency compared with conventional threshold-based irrigation?

## Proposed experiments

### Experiment 1: Soil-moisture prediction

Compare predicted soil moisture against later sensor measurements.

Metric:
- RMSE.
- MAE.

### Experiment 2: Irrigation optimisation

Compare:
- Fixed-threshold irrigation.
- Predictive irrigation recommendations.

Measure:
- Estimated water requirement.
- Timing of irrigation.
- Number of unnecessary irrigation events.
- Predicted soil-water conditions.

### Experiment 3: Multimodal stress assessment

Compare:
- Sensor-only model.
- Satellite-only model.
- Combined sensor and satellite model.

Evaluate:
- Precision.
- Recall.
- F1 score.

Only conduct this experiment when appropriate ground-truth labels are available.

### Experiment 4: Digital-twin validation

Compare predicted soil-water behaviour with observed moisture changes.

Evaluate:
- Prediction error.
- Response to irrigation.
- Model calibration.
- Performance under different scenarios.

### Experiment 5: Decision-support usefulness

Compare how users understand and evaluate decisions with and without the what-if simulation.

Do not claim real-world yield improvements or actual water savings without appropriate field trials.

---

# 11. DEMONSTRATION SCENARIO

For the final demonstration, create a clearly labelled example farm divided into five zones.

The demonstration may use simulated values initially.

### Scenario

Zone C has a decreasing soil-moisture trend.

The weather module indicates that significant rainfall is not expected.

The system identifies a potential water-stress risk.

The user opens Zone C.

The dashboard displays:
- Current sensor measurements.
- Historical moisture trend.
- Available satellite observation.
- Weather information.
- Predicted soil-water condition.

The user opens the digital twin.

They simulate different irrigation quantities.

The system displays:
- Predicted moisture curves.
- Estimated water usage.
- Scenario comparisons.
- Suggested intervention.

The recommendation engine explains why a particular option is preferred.

This demonstration should clearly show the difference between ordinary monitoring and predictive decision support.

---

# 12. TEAM ORGANISATION

The project team is CTRL Z.

Suggested responsibilities for a four-member team:

### Member 1: Frontend and Visualisation

- React.
- Dashboard.
- Leaflet maps.
- Charts.
- Digital-twin interface.

### Member 2: Backend and Database

- FastAPI.
- PostgreSQL.
- PostGIS.
- API development.
- Data management.

### Member 3: Hardware and IoT

- ESP32.
- Sensors.
- Calibration.
- Communication.
- Hardware testing.

### Member 4: AI and Modelling

- Soil-water modelling.
- Machine learning.
- Satellite processing.
- Prediction evaluation.
- Digital-twin intelligence.

Team members should understand the overall architecture, even when individual responsibilities are divided.

---

# 13. PROJECT NOVELTY AND USP

KrishiSense does not claim that soil sensors, NDVI, machine learning or agricultural dashboards are individually new inventions.

Its intended contribution is the integration of these components into a zone-specific predictive decision-support system.

### Main differentiators

1. **Predictive rather than purely reactive monitoring:** Estimate future field conditions instead of only displaying current readings.

2. **Agricultural Digital Twin:** Maintain a dynamic model of field zones and simulate interventions.

3. **Multimodal intelligence:** Combine ground sensors, satellite observations and weather information.

4. **Zone-specific optimisation:** Recommend different interventions for different parts of the same farm.

5. **Explainable recommendations:** Show the data and reasoning behind each decision.

6. **Practical agricultural design:** Consider sensor calibration, data gaps, connectivity and farmer usability.

### Proposed USP statement

"KrishiSense transforms agricultural field monitoring into predictive farm intelligence by integrating IoT-based ground observations, satellite-derived vegetation information, weather data and a dynamic agricultural digital twin to simulate and optimise zone-specific farming decisions."

---

# 14. IMPORTANT ENGINEERING AND RESEARCH CONSTRAINTS

These rules must be followed throughout development.

1. Never present simulated measurements as live sensor data.
2. Do not hardcode arbitrary crop thresholds and present them as scientifically validated.
3. Calibrate soil-moisture sensors.
4. Account for sensor faults and missing observations.
5. Do not treat NDVI as a definitive diagnosis of crop disease.
6. Do not claim satellite imagery provides continuous real-time monitoring.
7. Do not use unvalidated NPK readings to generate confident nutrient recommendations.
8. Do not claim guaranteed water savings or yield improvements.
9. Record model versions and prediction assumptions.
10. Clearly distinguish measurements, estimates, predictions and recommendations.
11. Validate the digital twin against real observations whenever possible.
12. Keep farmers in control of consequential agricultural decisions.

---

# 15. INITIAL PROJECT DIRECTORY STRUCTURE

Proposed monorepo:

```text
KrishiSense/
│
├── frontend/
│   ├── public/
│   └── src/
│       ├── components/
│       ├── pages/
│       ├── maps/
│       ├── charts/
│       ├── services/
│       └── styles/
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   ├── database/
│   │   ├── core/
│   │   └── main.py
│   ├── tests/
│   └── requirements.txt
│
├── hardware/
│   ├── esp32/
│   ├── sensors/
│   └── documentation/
│
├── intelligence/
│   ├── irrigation/
│   ├── crop_stress/
│   ├── satellite/
│   ├── digital_twin/
│   └── evaluation/
│
├── data/
│   ├── sample/
│   └── documentation/
│
├── docs/
│   ├── architecture/
│   ├── research/
│   ├── api/
│   └── development/
│
├── .env.example
├── .gitignore
├── README.md
└── docker-compose.yml
```

This is a proposed structure. It can be adjusted during implementation.

---

# 16. DEVELOPMENT PRINCIPLES FOR CODEX

The project will be developed with assistance from ChatGPT and Codex.

Codex should act as a senior software engineer and technical collaborator.

It must follow these rules:

1. Understand the complete project before writing code.
2. Do not attempt to build every module in a single step.
3. Build the project incrementally.
4. Explain architectural decisions.
5. Maintain readable, modular and maintainable code.
6. Use environment variables for credentials and configuration.
7. Never expose API keys in source code.
8. Add error handling and input validation.
9. Create appropriate tests.
10. Maintain database migrations.
11. Document API endpoints.
12. Keep frontend and backend responsibilities separate.
13. Do not fabricate external API responses.
14. Do not fabricate sensor measurements.
15. Use clearly labelled demo data when real data is unavailable.
16. Verify each development phase before proceeding.
17. Preserve existing working functionality when adding new modules.
18. Maintain Git commits at meaningful milestones.
19. Avoid unnecessary dependencies.
20. Do not introduce complex AI models without a clear purpose and a validation plan.

---

# 17. MASTER PROMPT FOR A NEW CHATGPT ACCOUNT

The following prompt should be provided to another ChatGPT account together with this project document.

**PROMPT START**

You are now the lead technical architect, senior full-stack developer, AI/ML engineer and research mentor for my project, KrishiSense 2.0.

I have provided you with the complete project specification.

Your responsibility is to help me turn this concept into a working, technically sound and research-oriented precision-agriculture platform.

First, understand the complete project document.

Do not immediately start generating random code.

I want you to:

1. Analyse the entire project architecture.
2. Identify missing technical decisions and potential weaknesses.
3. Review whether the proposed technology stack is appropriate.
4. Identify the minimum viable product and separate it from future extensions.
5. Create a detailed implementation plan.
6. Define the backend APIs and database schema.
7. Define how the frontend, hardware, satellite services and intelligence engine communicate.
8. Identify the first development milestone.
9. Generate detailed, implementation-ready prompts for Codex.
10. Help me implement, debug, test and improve the project step by step.

### Critical expectations

- Treat the Agricultural Digital Twin as the central flagship feature.
- Focus first on a reliable zone-level monitoring and irrigation intelligence foundation.
- Do not build disease detection, nutrient prediction, drone integration and automation before the core system works.
- Use actual data wherever possible.
- Clearly label simulated data.
- Prioritise scientific validation over impressive but unsupported claims.
- Explain technical concepts in beginner-friendly language when I need them.
- Make architectural decisions suitable for a serious engineering student project.
- Do not overcomplicate the initial implementation.
- Keep the code modular and suitable for future expansion.

### Working method

For every development phase:

1. Explain the objective.
2. Identify the files and components to be created or modified.
3. Prepare a detailed Codex prompt.
4. Explain the expected output.
5. Give testing instructions.
6. Review errors and implementation results.
7. Confirm that the phase works before moving to the next one.

When generating Codex prompts, make them specific enough that Codex understands the existing architecture, expected behaviour, constraints and acceptance criteria.

Do not assume that a feature has been implemented simply because it appears in this specification.

Maintain a distinction between:
- Planned features.
- Features currently under development.
- Implemented features.
- Tested and verified features.

**Your first task:** Analyse the KrishiSense specification and produce the final technical architecture, a realistic MVP scope, the initial database design and a phased development strategy. Then prepare the first Codex prompt for setting up the project repository and software foundation.

**PROMPT END**

---

# 18. FINAL PROJECT DEFINITION

KrishiSense 2.0 is an AI-powered precision-agriculture platform centred on an agricultural digital twin.

It combines IoT sensor observations, satellite vegetation monitoring, weather information, soil-water modelling and predictive analytics to understand the condition of individual agricultural zones.

Its main objective is to help users make better irrigation decisions by predicting future soil-water conditions and comparing possible interventions through simulation.

The project will be developed as a modular platform, beginning with field zoning, sensor integration and predictive irrigation, followed by the digital twin, scenario simulation and additional farmer-support features.

**The ultimate goal is not simply to build another agricultural dashboard. It is to build a system that can understand a field, estimate how it may change and help determine what should be done next.**