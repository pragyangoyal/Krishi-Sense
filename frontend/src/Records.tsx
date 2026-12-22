import { useEffect, useState } from "react";
import { BookmarkPlus } from "lucide-react";
import {
  api,
  fmt,
  type Farm,
  type Result,
  type Week,
  type Zone,
} from "./domain";
import { Comparison } from "./Insights";
import { Modal } from "./Editor";
import "./records.css";

type Revision = {
  id: number;
  created_at: string;
  kind: "imported" | "created" | "edited";
  farm: Farm;
};
type Run = {
  id: number;
  created_at: string;
  revision_id: number;
  zone_index: number;
  zone: Zone;
  weather: Week;
  dose_mm: number;
  delay_days: number;
  result: Result;
};
type SaveProps = {
  farm: Farm;
  zone: Zone;
  week: Week;
  dose: number;
  delay: number;
  result: Result;
};
const dateTime = (value: string) => new Date(value).toLocaleString();
const revisionNames = {
  imported: "First recorded state",
  created: "Farm created",
  edited: "Farm edited",
};

export function SaveRun(props: SaveProps) {
  if (!props.farm.id) return null;
  // Reset feedback when a different result is displayed.
  return (
    <SaveCurrent
      key={JSON.stringify([
        props.farm.id,
        props.zone,
        props.week,
        props.dose,
        props.delay,
        props.result.model,
      ])}
      {...props}
    />
  );
}
function SaveCurrent({ farm, zone, week, dose, delay }: SaveProps) {
  const [requestId] = useState(() => crypto.randomUUID());
  const [saved, setSaved] = useState(false),
    [busy, setBusy] = useState(false),
    [error, setError] = useState("");
  async function save() {
    setBusy(true);
    setError("");
    try {
      await api<Run>("farms/" + farm.id + "/runs", "POST", {
        request_id: requestId,
        zone_index: farm.zones.indexOf(zone),
        zone,
        weather: week,
        dose_mm: dose,
        delay_days: delay,
      });
      setSaved(true);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <section className="card pad full">
      <div className="line wrap">
        <div>
          <h2>Save this simulation</h2>
          <p>
            {zone.name} · {week.days[0].date} · {week.source} weather
          </p>
        </div>
        <button className="primary" onClick={save} disabled={saved || busy}>
          <BookmarkPlus />
          {busy ? "Saving…" : saved ? "Run saved" : "Save run"}
        </button>
      </div>
      {saved && <p role="status">Saved in farm history.</p>}
      {error && <p role="alert">{error}</p>}
    </section>
  );
}
function RevisionDetail({ revision }: { revision: Revision }) {
  const f = revision.farm;
  return (
    <div className="stack">
      <p>
        {dateTime(revision.created_at)} · {revisionNames[revision.kind]}
      </p>
      <div>
        <h2>{f.name}</h2>
        <p>
          {f.latitude}, {f.longitude} · {f.zones.length} zones
        </p>
      </div>
      {f.zones.map((z) => (
        <section key={z.name} className="card pad">
          <h2>{z.name}</h2>
          <p>
            {z.crop} · {z.stage} · {z.soil}
          </p>
          <p>
            {fmt(z.area_ha)} ha · {fmt(z.water_mm)} / {fmt(z.capacity_mm)} mm
            available · Kc {fmt(z.kc)}
          </p>
          {!!z.boundary?.length && (
            <details>
              <summary>Boundary coordinates</summary>
              <p>Longitude, latitude</p>
              <ol>
                {z.boundary.map(([x, y], i) => (
                  <li key={i}>
                    {x}, {y}
                  </li>
                ))}
              </ol>
            </details>
          )}
        </section>
      ))}
    </div>
  );
}
function RunDetail({ run }: { run: Run }) {
  return (
    <div className="stack">
      <p>
        Saved {dateTime(run.created_at)} · Farm record #{run.revision_id}
      </p>
      <div>
        <h2>{run.zone.name}</h2>
        <p>
          {run.zone.crop} · {run.zone.soil} · {run.zone.stage} ·{" "}
          {fmt(run.zone.area_ha)} ha
        </p>
        <p>
          {fmt(run.zone.water_mm)} mm available · {fmt(run.zone.capacity_mm)} mm
          capacity · Kc {fmt(run.zone.kc)}
        </p>
        <p>
          {fmt(run.dose_mm)} mm per application · Custom date{" "}
          {run.weather.days[run.delay_days].date}
        </p>
      </div>
      <details>
        <summary>Saved weather inputs</summary>
        <p>
          Source reported by the dashboard · {run.weather.source}
          {run.weather.fetched_at &&
            " · Fetched " + dateTime(run.weather.fetched_at)}{" "}
          {run.weather.timezone}
        </p>
        <div className="scroll">
          <table>
            <thead>
              <tr>
                <th>Date</th>
                <th>Mean °C</th>
                <th>Rain (mm)</th>
                <th>ET₀ (mm)</th>
              </tr>
            </thead>
            <tbody>
              {run.weather.days.map((d) => (
                <tr key={d.date}>
                  <td>{d.date}</td>
                  <td>{fmt(d.temp_c)}</td>
                  <td>{fmt(d.rain_mm)}</td>
                  <td>{fmt(d.et0_mm)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
      <Comparison
        result={run.result}
        zone={run.zone}
        week={run.weather}
        dose={run.dose_mm}
        delay={run.delay_days}
      />
    </div>
  );
}

export function Records({ farm }: { farm: Farm }) {
  const [tab, setTab] = useState<"runs" | "revisions">("runs");
  return (
    <div className="stack">
      {farm.id <= 0 ? (
        <section className="card pad">
          <h2>Choose a saved farm</h2>
          <p>
            Open a farm from My farms to review its records and simulations.
          </p>
        </section>
      ) : (
        <>
          <div className="row">
            <button
              className="outline"
              aria-pressed={tab === "runs"}
              onClick={() => setTab("runs")}
            >
              Saved runs
            </button>
            <button
              className="outline"
              aria-pressed={tab === "revisions"}
              onClick={() => setTab("revisions")}
            >
              Farm records
            </button>
          </div>
          <RecordList key={farm.id + tab} farmId={farm.id} tab={tab} />
        </>
      )}
    </div>
  );
}
function RecordList({
  farmId,
  tab,
}: {
  farmId: number;
  tab: "runs" | "revisions";
}) {
  const [offset, setOffset] = useState(0),
    [attempt, setAttempt] = useState(0);
  const [rows, setRows] = useState<(Run | Revision)[]>([]),
    [busy, setBusy] = useState(true),
    [error, setError] = useState(""),
    [selected, setSelected] = useState<Run | Revision | null>(null);
  const size = 10;
  useEffect(() => {
    const c = new AbortController();
    setBusy(true);
    setError("");
    api<(Run | Revision)[]>(
      "farms/" +
        farmId +
        "/" +
        tab +
        "?limit=" +
        (size + 1) +
        "&offset=" +
        offset,
      "GET",
      undefined,
      c.signal,
    )
      .then((data) => {
        if (!c.signal.aborted) setRows(data);
      })
      .catch((e) => {
        if (!c.signal.aborted) setError(e.message);
      })
      .finally(() => {
        if (!c.signal.aborted) setBusy(false);
      });
    return () => c.abort();
  }, [tab, farmId, offset, attempt]);
  return (
    <section className="card pad stack" aria-busy={busy}>
      {busy ? (
        <p role="status">Loading history…</p>
      ) : error ? (
        <>
          <p role="alert">{error}</p>
          <button className="outline" onClick={() => setAttempt((n) => n + 1)}>
            Retry
          </button>
        </>
      ) : (
        <>
          {!rows.length && (
            <p>
              {tab === "runs"
                ? "No saved simulations yet. Choose Save run in the simulation lab."
                : "No farm records on this page."}
            </p>
          )}
          {rows.slice(0, size).map((row) => (
            <button
              key={row.id}
              className="record-link"
              onClick={() => setSelected(row)}
            >
              <div>
                <b>
                  {"result" in row
                    ? row.zone.name + " · " + fmt(row.dose_mm) + " mm"
                    : revisionNames[row.kind] + " · " + row.farm.name}
                </b>
                <p>
                  {dateTime(row.created_at)} ·{" "}
                  {"result" in row
                    ? row.weather.source + " weather"
                    : row.farm.zones.length + " zones"}
                </p>
              </div>
              <span>Review</span>
            </button>
          ))}
          {(offset > 0 || rows.length > size) && (
            <div className="row">
              <button
                className="outline"
                disabled={!offset}
                onClick={() => setOffset(offset - size)}
              >
                Newer
              </button>
              <button
                className="outline"
                disabled={rows.length <= size}
                onClick={() => setOffset(offset + size)}
              >
                Older
              </button>
            </div>
          )}
        </>
      )}
      {selected && (
        <Modal
          wide
          title={"result" in selected ? "Saved simulation" : "Farm record"}
          close={() => setSelected(null)}
        >
          {"result" in selected ? (
            <RunDetail run={selected} />
          ) : (
            <RevisionDetail revision={selected} />
          )}
        </Modal>
      )}
    </section>
  );
}
