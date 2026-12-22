# Seven day irrigation comparison

`bucket-v1` compares schedules for one zone using the same initial water and the same week of weather. It answers how much plant-available water would remain each evening under those assumptions. This is an uncalibrated simulation. A zero shortfall does not establish a healthy crop or prove that delaying irrigation is safe.

## Inputs and interpretation

| Input | Meaning |
| --- | --- |
| `area_ha` | Zone area in hectares. Area scales volumes only. |
| `capacity_mm` | Assumed plant-available storage between wilting point and field capacity, in mm across the root zone. |
| `water_mm` | Available storage at the start of the first local day. Zero means no extractable water remains in the model. |
| `kc` | Constant crop coefficient for this week. The user supplies it. Crop, soil and stage names alone do not determine coefficients. |
| `dose_mm` | Net irrigation depth reaching the soil per event. Withdrawals from a reservoir or well may be greater. |
| `delay_days` | Zero-based offset for the custom event, from 0 to 6. |
| `days` | Seven consecutive dates with rain and reference evapotranspiration in mm per day and daily mean temperature in °C. Temperature is displayed for context and does not multiply demand again. |

See the running application's `/docs` for numeric bounds and API examples. These bounds guard against malformed inputs. They do not specify agronomic recommendations.

## Daily balance

The potential crop demand follows [FAO Irrigation and Drainage Paper 56, chapter 6, equation 58](https://www.fao.org/4/X0490E/x0490e0b.htm). The interpretation of root-zone storage follows the description of total available water in [chapter 8, equation 82](https://www.fao.org/4/X0490E/x0490e0e.htm). The following daily update is a simplified model. It omits FAO's gradual stress response.

```text
supply   = opening storage + rain + irrigation
drainage = max(0, supply - capacity)
retained = min(supply, capacity)
demand   = kc × et0
used     = min(demand, retained)
closing  = retained - used
unmet    = demand - used
```

The calculation credits all rain and irrigation before any water use. It sends excess water out of the root zone immediately. Closing storage becomes the next day's opening storage. The model omits runoff, capillary rise, snowmelt, evolving root depth and within-day timing. A forecast fetched at noon still covers the full local day. Using a noon storage estimate could count earlier rain twice.

An example uses a 1.5 ha zone with 30 mm of capacity and 0 mm available. Applying 30 mm provides 450 m³ because 1 mm over 1 ha equals 10 m³. With no rain, a coefficient of 1.25 and reference evapotranspiration of 4 mm per day, daily demand is 5 mm. The model closes day one at 25 mm and day six at zero. It reports 5 mm of unmet demand on day seven.

## Ranking and comparison

The endpoint `POST /api/simulate` compares waiting all week, irrigating on day one, irrigating on day two and irrigating at the chosen offset. It first minimizes cumulative unmet demand, then total irrigation, then drainage. It rounds deficits and drainage to six decimal places in mm for ranking. Unresolved ties use the listed order. The response lists other tied choices with different application schedules in `tied_ids`.

The separate baseline repeats the dose whenever morning storage is below half of capacity, before considering rain. This illustrative threshold has no crop-specific calibration. Repeated applications give it a different water budget, so it is excluded from the ranking. It can meet more demand than the selected single application.

The ranking ignores end-of-week reserve, a deficit's timing, costs and weather uncertainty. It cannot determine an optimal dose or diagnose stress. An equal shortfall on two different dates can yield a tie.

## Forecast provenance

`GET /api/weather?latitude=30.9&longitude=75.85` sends the requested coordinates to the [Open-Meteo forecast service](https://open-meteo.com/en/docs). The response includes the forecast grid coordinates, local time zone and UTC retrieval timestamp. Retrieval time is distinct from model issue time. The grid can differ from the field location.

| Returned field | Open-Meteo daily series |
| --- | --- |
| `rain_mm` | `rain_sum` plus `showers_sum`, excluding snow |
| `et0_mm` | `et0_fao_evapotranspiration` |
| `temp_c` | `temperature_2m_mean` |

The adapter checks units and dates, permits a short private browser cache and retries one 502, 503 or 504 response within a ten-second deadline. It returns an explicit error for stale, invalid, incomplete or unavailable forecasts. Demo inputs must be selected and labelled separately. The simulation accepts numeric inputs without authenticating their provenance. For reproducibility retain the exact inputs, their source, the fetch time and the returned model version with each future saved run.

## Verification

From the repository root run `python -m pytest backend/tests/test_twin.py backend/tests/test_weather.py`. Synthetic cases check arithmetic, ranking, conservation, boundary conditions and provider failures. For all schedules, opening storage plus total rain and irrigation must equal final storage plus cumulative use and drainage.

Field accuracy remains unknown. A validation study needs independently measured storage at matching depths and dates, recorded irrigation, locally justified coefficients and archived forecasts available at the decision time. Compare held-out errors by forecast horizon and site. Report water use alongside unmet demand and end storage to avoid counting depletion as savings.

## Historical replay and evaluation

The historical weather endpoint uses the [Open-Meteo historical weather archive](https://open-meteo.com/en/docs/historical-weather-api). These retrospective inputs are suitable for replay, but they are different from a forecast issued before a decision. The response retains the provider name, grid coordinates, timezone and retrieval time. Saved runs preserve those values.

`POST /api/evaluate` accepts up to 366 consecutive daily records. Supply capacity, initial available water, a crop coefficient, each day's rain, reference evapotranspiration and recorded irrigation. Supply independent end-of-day available-water observations when they exist. The endpoint reuses `daily_balance`, reports the prediction and signed error for each date, and calculates MAE and RMSE across dates that have observations. It never resets the prediction to the observed value, so error can accumulate across the period. The endpoint does not estimate parameters from the evaluation observations.

The public-data script `scripts/evaluate_public.py` downloads four small CSV files from the [SWIM2 research repository](https://github.com/MaritHendrickx/SWIM2) into the ignored `.qa` directory when needed. It maps the C58157 plot's 2023 daily rain, ET₀ and irrigation with four later 0–30 cm gravimetric measurements. It applies an assumed bulk density of 1.44 g/cm³ and 300 mm depth to convert those readings to available water using assumed volumetric field capacity 0.34 and wilting point 0.08. The sparse event table's blanks are interpreted as days with no listed irrigation. A constant Kc of 1 is an illustration, not a fitted coefficient. The resulting four-date MAE of 7.09 mm and RMSE of 7.61 mm are an exploratory check with limited independent observations. More sites, horizons, coefficients and held-out seasons are needed for a performance claim.
