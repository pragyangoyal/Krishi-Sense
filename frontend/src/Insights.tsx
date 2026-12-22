import { useState } from "react";
import {
  CloudRain,
  Sun,
  CloudSun,
  Check,
  Download,
  ArrowUpRight,
  Info,
  RefreshCw,
  Thermometer,
} from "lucide-react";
import {
  type Result,
  type Week,
  type Zone,
  fmt,
  stamp,
  weekday,
} from "./domain";

export function Weather({
  week,
  live,
  sample,
  busy,
  error,
  historical,
  historyStart,
  setHistoryStart,
}: {
  week: Week;
  live: () => void;
  sample: () => void;
  busy: boolean;
  error: string;
  historical: () => void;
  historyStart: string;
  setHistoryStart: (value: string) => void;
}) {
  const isSample = week.source === "Sample";
  return (
    <section className="card pad weather">
      <div className="line">
        <h2>7-day weather</h2>
        <button className="link" disabled={busy} onClick={live}>
          <RefreshCw size={14} className={busy ? "spin" : ""} />
          {busy ? "Loading…" : isSample ? "Get forecast" : "Refresh"}
        </button>
      </div>
      <p>
        {isSample ? (
          "Sample weather"
        ) : (
          <a href="https://open-meteo.com/" target="_blank" rel="noreferrer">
            Open-Meteo
          </a>
        )}{" "}
        · {stamp(week.days[0].date)} – {stamp(week.days[6].date)}
      </p>
      <div className="row wrap">
        <label>
          Historical week starting
          <input
            type="date"
            value={historyStart}
            onChange={(e) => setHistoryStart(e.target.value)}
            max={new Date(Date.now() - 13 * 86400000)
              .toISOString()
              .slice(0, 10)}
          />
        </label>
        <button
          className="outline"
          disabled={busy || !historyStart}
          onClick={historical}
        >
          Load past weather
        </button>
      </div>
      <div className="days">
        {week.days.map(({ date, temp_c, rain_mm, et0_mm }, i) => {
          const Icon = rain_mm
            ? CloudRain
            : !isSample
              ? Thermometer
              : i % 3 === 2
                ? CloudSun
                : Sun;
          return (
            <div key={date} title={"Reference ET " + fmt(et0_mm) + " mm"}>
              <span>{weekday(date)}</span>
              <Icon
                size={23}
                color={rain_mm ? "#4382be" : "#e6a423"}
                fill={rain_mm ? "#e5f5ff" : "#fff0bd"}
              />
              <b>{Math.round(temp_c)}°</b>
              <small>{fmt(rain_mm)}</small>
            </div>
          );
        })}
      </div>
      <div className="line muted">
        <small>Mean °C · Rain in mm</small>
        {!isSample && (
          <button className="link" disabled={busy} onClick={sample}>
            Use sample
          </button>
        )}
      </div>
      {week.fetched_at && (
        <p>
          Fetched {new Date(week.fetched_at).toLocaleString()} · {week.timezone}
        </p>
      )}
      {error && (
        <p role="alert">
          {error} Showing {week.source.toLowerCase()} inputs.
        </p>
      )}
      <details>
        <summary>Weather inputs</summary>
        <p>
          Get forecast shares the farm coordinates with Open-Meteo. The model
          uses full local days, including any rain earlier today.
        </p>
        <table>
          <thead>
            <tr>
              <th>Day</th>
              <th>Rain (mm)</th>
              <th>ET₀ (mm)</th>
            </tr>
          </thead>
          <tbody>
            {week.days.map((d) => (
              <tr key={d.date}>
                <td>{stamp(d.date)}</td>
                <td>{fmt(d.rain_mm)}</td>
                <td>{fmt(d.et0_mm)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </details>
    </section>
  );
}
type ModelProps = {
  result: Result;
  zone: Zone;
  week: Week;
  dose: number;
  delay: number;
};
const names: Record<string, string> = {
  wait: "No irrigation",
  now: "Irrigate today",
  tomorrow: "Tomorrow",
  custom: "Custom day",
  baseline: "Threshold rule",
};
export function Chart({
  result,
  zone,
  week,
  dose,
  delay,
  lab,
  open,
  choice,
  setChoice,
}: ModelProps & {
  lab: boolean;
  open: () => void;
  choice: string;
  setChoice: (c: string) => void;
}) {
  const [hover, setHover] = useState<number | null>(null);

  const chosen = lab ? choice : "now";
  const series = [
    result.scenarios[0],
    result.scenarios.find((s) => s.id === chosen)!,
  ];
  const shades = ["#cc8525", "#18795b"];
  const data = series.map((s) => [zone.water_mm, ...s.water_mm]);
  const top = Math.max(4, Math.ceil(Math.max(...data.flat()) / 4) * 4);
  const y = (v: number) => 100 - (v / top) * 100;
  const dates = ["Start", ...week.days.map((d) => weekday(d.date))];
  const label =
    chosen === "now"
      ? "today"
      : chosen === "custom"
        ? weekday(week.days[delay].date)
        : "tomorrow";
  return (
    <section className="card pad">
      <div className="line">
        <h2>Water outlook</h2>
        {lab ? (
          <select
            aria-label="Chart scenario"
            value={choice}
            onChange={(e) => setChoice(e.target.value)}
          >
            {result.scenarios.slice(1).map((s) => (
              <option value={s.id} key={s.id}>
                {names[s.id]}
              </option>
            ))}
          </select>
        ) : (
          <button className="link" onClick={open}>
            Compare <ArrowUpRight size={16} />
          </button>
        )}
      </div>
      <p>{zone.name} · Available root-zone water (mm)</p>
      <div className="key">
        <span>
          <i />
          {chosen === "baseline"
            ? "Threshold rule"
            : fmt(dose) + " mm " + label}
        </span>
        <span>
          <i />
          No irrigation
        </span>
      </div>
      <div className="chart" onMouseLeave={() => setHover(null)}>
        {[0, 1, 2, 3, 4].map((n) => (
          <div className="gridline" key={n} style={{ top: n * 25 + "%" }}>
            <span>{fmt((top * (4 - n)) / 4)}</span>
          </div>
        ))}
        <svg
          width="100%"
          height="100%"
          viewBox="0 0 700 100"
          preserveAspectRatio="none"
        >
          <defs>
            <linearGradient id="area" x2="0" y2="1">
              <stop stopColor="#31986d" stopOpacity=".24" />
              <stop offset="1" stopColor="#31986d" stopOpacity=".01" />
            </linearGradient>
          </defs>
          <polygon
            points={
              "0,100 " +
              data[1].map((v, i) => i * 100 + "," + y(v)).join(" ") +
              " 700,100"
            }
            fill="url(#area)"
          />
          {data.map((line, i) => (
            <polyline
              key={i}
              points={line.map((v, j) => j * 100 + "," + y(v)).join(" ")}
              stroke={shades[i]}
              strokeDasharray={i ? "" : "5 5"}
              vectorEffect="non-scaling-stroke"
              strokeWidth={2.5}
              strokeLinejoin="round"
              fill="none"
            />
          ))}
        </svg>
        {dates.map((date, i) => (
          <button
            key={i}
            className="tick"
            style={{ left: (i * 100) / 7 + "%" }}
            onFocus={() => setHover(i)}
            onBlur={() => setHover(null)}
            onMouseEnter={() => setHover(i)}
            onClick={() => setHover(i)}
            aria-label={
              date +
              " without irrigation " +
              fmt(data[0][i]) +
              " mm, with irrigation " +
              fmt(data[1][i]) +
              " mm"
            }
          >
            {data.map((line, j) => (
              <i
                key={j}
                style={{ top: y(line[i]) + "%", borderColor: shades[j] }}
              />
            ))}
            <span>{date}</span>
          </button>
        ))}
        {hover !== null && (
          <aside
            style={{
              left: Math.max(15, Math.min(85, (hover * 100) / 7)) + "%",
            }}
          >
            {hover ? stamp(week.days[hover - 1].date) : "Start"}
            <br />
            With · {fmt(data[1][hover])} mm
            <br />
            Without · {fmt(data[0][hover])} mm
          </aside>
        )}
      </div>
    </section>
  );
}

export function Comparison(props: ModelProps) {
  const { result, week, zone, dose, delay } = props;
  function download() {
    const blob = new Blob(
      [
        JSON.stringify(
          { zone, week, dose_mm: dose, delay_days: delay, result },
          null,
          2,
        ),
      ],
      { type: "application/json" },
    );
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "krishisense-" + week.days[0].date + ".json";
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  }
  return (
    <section className="card pad full">
      <div className="line">
        <h2>Scenario comparison</h2>
        <button className="link" onClick={download}>
          <Download size={16} /> Export run
        </button>
      </div>
      <p>
        {zone.name} · {week.source} weather · {result.model}
      </p>
      <div className="reason">
        <Info size={18} />
        <div>
          <b>
            Model result · {names[result.recommended_id]}
            {result.tied_ids.length ? " (tied)" : ""}
          </b>
          <p>{result.explanation}</p>
        </div>
      </div>
      <div className="scroll">
        <table>
          <thead>
            <tr>
              <th>Schedule</th>
              <th>Applied (mm)</th>
              <th>Water (m³)</th>
              <th>Final (mm)</th>
              <th>Drainage (mm)</th>
              <th>Unmet (mm)</th>
            </tr>
          </thead>
          <tbody>
            {result.scenarios.map((s) => (
              <tr key={s.id}>
                <td>
                  {names[s.id]}
                  {s.id === "custom"
                    ? " · " + stamp(week.days[delay].date)
                    : ""}{" "}
                  {(result.recommended_id === s.id ||
                    result.tied_ids.includes(s.id)) && (
                    <Check size={16} aria-label="Top ranked" />
                  )}
                </td>
                {[
                  s.irrigation_mm,
                  s.volume_m3,
                  s.water_mm[6],
                  s.drainage_mm,
                  s.unmet_mm,
                ].map((v, i) => (
                  <td key={i}>{fmt(v)}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p>
        Single-dose options rank by lowest unmet demand, then water applied,
        then drainage. The threshold rule applies {fmt(dose)} mm each morning
        below half capacity and is excluded from ranking.
      </p>
      <details>
        <summary>How this model works</summary>
        <p>
          Each day adds rain and net irrigation to stored water. Water above{" "}
          {fmt(zone.capacity_mm)} mm drains away. Potential demand is reference
          evapotranspiration (ET₀) × Kc ({zone.kc}). Demand above available
          storage is unmet. The model omits runoff, gradual crop stress and
          forecast uncertainty. Equal scores can hide differences in timing and
          final storage.
        </p>
      </details>
    </section>
  );
}
