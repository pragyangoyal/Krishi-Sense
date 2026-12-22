import { useEffect, useRef, useState } from "react";
import { Satellite } from "lucide-react";
import { api, fmt, type Farm } from "./domain";
import "./satellite.css";

interface Observation {
  id: number;
  pixel_size_m: number;
  scene_id: string;
  source: string;
  acquired_at: string;
  cloud_pct: number | null;
  ndvi: number | null;
  clear_pixels: number;
  total_pixels: number;
  clear_pct: number;
}

const PAGE_SIZE = 20;
const palette = [
  ["#a34936", "−1 to <−0.2"],
  ["#dd9649", "−0.2 to <0.2"],
  ["#edd57f", "0.2 to <0.4"],
  ["#95be69", "0.4 to <0.6"],
  ["#247749", "0.6 to 1"],
  ["#a0a8a4", "Masked"],
];

function Trend({ rows }: { rows: Observation[] }) {
  const readings = rows.filter((row) => row.ndvi !== null).reverse();
  if (readings.length < 2)
    return (
      <p>Save at least two observations with usable pixels to plot a trend.</p>
    );
  const start = Date.parse(readings[0].acquired_at);
  const end = Date.parse(readings[readings.length - 1].acquired_at);
  return (
    <svg
      className="ndvi-trend"
      viewBox="0 0 480 140"
      role="img"
      aria-label="Saved mean NDVI readings by acquisition time. Values are listed in the table."
    >
      {[-1, 0, 1].map((value) => (
        <g key={value}>
          <line
            x1={38}
            x2={465}
            y1={70 - value * 55}
            y2={70 - value * 55}
            stroke="#d6ded7"
          />
          <text x={8} y={74 - value * 55}>
            {value}
          </text>
        </g>
      ))}
      {readings.map((row) => (
        <circle
          key={row.id}
          r={4}
          fill="#247749"
          cx={
            end > start
              ? 42 +
                (416 * (Date.parse(row.acquired_at) - start)) / (end - start)
              : 250
          }
          cy={70 - row.ndvi! * 55}
        >
          <title>
            {row.acquired_at.slice(0, 10)} · {row.ndvi!.toFixed(3)}
          </title>
        </circle>
      ))}
      <text x={38} y={138}>
        {readings[0].acquired_at.slice(0, 10)}
      </text>
      <text x={465} y={138} textAnchor="end">
        {readings[readings.length - 1].acquired_at.slice(0, 10)}
      </text>
    </svg>
  );
}

export function SatellitePanel({ farm, index }: { farm: Farm; index: number }) {
  const zone = farm.zones[index];
  const today = new Date().toISOString().slice(0, 10);
  const [end, setEnd] = useState(today);
  const [observation, setObservation] = useState<Observation>();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [rows, setRows] = useState<Observation[]>([]);
  const [offset, setOffset] = useState(0);
  const [refresh, setRefresh] = useState(0);
  const [historyError, setHistoryError] = useState("");
  const [historyBusy, setHistoryBusy] = useState(true);
  const request = useRef<AbortController | null>(null);
  const detail = useRef<HTMLHeadingElement>(null);
  const path = "farms/" + farm.id + "/zones/" + index + "/ndvi";
  useEffect(() => () => request.current?.abort(), []);
  useEffect(() => {
    if (observation) detail.current?.focus();
  }, [observation]);
  useEffect(() => {
    if (!farm.id || !zone.boundary?.length) return;
    const controller = new AbortController();
    setHistoryBusy(true);
    setHistoryError("");
    api<Observation[]>(
      path + "/history?limit=" + (PAGE_SIZE + 1) + "&offset=" + offset,
      "GET",
      undefined,
      controller.signal,
    )
      .then(setRows)
      .catch((e) => {
        if (!controller.signal.aborted) setHistoryError(e.message);
      })
      .finally(() => {
        if (!controller.signal.aborted) setHistoryBusy(false);
      });
    return () => controller.abort();
  }, [path, farm.id, zone.boundary, offset, refresh]);
  async function lookup(date: string) {
    const controller = new AbortController();
    request.current = controller;
    setBusy(true);
    setError("");
    setObservation(undefined);
    setEnd(date);
    try {
      const value = await api<Observation>(
        path + "?end_date=" + encodeURIComponent(date),
        "POST",
        undefined,
        controller.signal,
      );
      setObservation(value);
      setOffset(0);
      setRefresh((count) => count + 1);
    } catch (e) {
      if (!controller.signal.aborted) setError((e as Error).message);
    } finally {
      if (!controller.signal.aborted) setBusy(false);
    }
  }
  function earlier() {
    if (!observation) return;
    const previous = new Date(observation.acquired_at);
    previous.setUTCDate(previous.getUTCDate() - 1);
    void lookup(previous.toISOString().slice(0, 10));
  }
  return (
    <section className="card pad stack full">
      <h2>
        <Satellite size={19} /> Satellite vegetation index
      </h2>
      {farm.id === 0 || !zone.boundary?.length ? (
        <p>
          Draw and save a zone boundary on your own farm to retrieve Sentinel-2
          observations.
        </p>
      ) : (
        <>
          <p>
            {zone.name} · Search a 30-day window for a Sentinel-2 observation.
            Each successful lookup saves the map and its readings. The imagery
            provider receives the zone location.
          </p>
          <form
            className="row wrap"
            onSubmit={(e) => {
              e.preventDefault();
              void lookup(end);
            }}
          >
            <label>
              Through date (UTC)
              <input
                type="date"
                required
                max={today}
                disabled={busy}
                value={end}
                onChange={(e) => {
                  setEnd(e.target.value);
                  setObservation(undefined);
                  setError("");
                }}
              />
            </label>
            <button className="outline" disabled={busy}>
              {busy ? "Reading imagery…" : "Find and save observation"}
            </button>
          </form>
          {error && <p role="alert">{error}</p>}
          {observation && (
            <div className="stack">
              <div>
                <h3 ref={detail} tabIndex={-1}>
                  {observation.ndvi === null
                    ? "No usable NDVI"
                    : "Mean NDVI " + observation.ndvi.toFixed(3)}
                </h3>
                <p>
                  Acquired{" "}
                  {new Date(observation.acquired_at)
                    .toISOString()
                    .slice(0, 16)
                    .replace("T", " ")}{" "}
                  UTC · {fmt(observation.clear_pixels)} of{" "}
                  {fmt(observation.total_pixels)} zone pixels usable (
                  {fmt(observation.clear_pct)}%)
                </p>
              </div>
              <p>
                {observation.source} · {observation.scene_id}
                {observation.cloud_pct !== null
                  ? " · Scene cloud cover " + fmt(observation.cloud_pct) + "%"
                  : ""}
              </p>
              {observation.total_pixels > 0 ? (
                <figure className="ndvi-map">
                  <img
                    src={"/api/" + path + "/history/" + observation.id + "/map"}
                    alt={
                      "Satellite NDVI map of " +
                      zone.name +
                      " on " +
                      observation.acquired_at.slice(0, 10)
                    }
                  />
                  <figcaption>
                    North up in the satellite grid ·{" "}
                    {fmt(observation.pixel_size_m)} m per pixel
                  </figcaption>
                </figure>
              ) : (
                <p>
                  This boundary contains no satellite pixel centres. There is no
                  spatial reading for this scene.
                </p>
              )}
              <ul className="ndvi-key" aria-label="NDVI colour scale">
                {palette.map(([color, label]) => (
                  <li key={label}>
                    <i style={{ background: color }} />
                    {label}
                  </li>
                ))}
              </ul>
              <p>
                NDVI measures the difference between near-infrared and red
                reflectance. Cloud masking and the number of usable pixels
                affect comparisons between dates.
              </p>
              <button className="link" disabled={busy} onClick={earlier}>
                Find earlier observation
              </button>
            </div>
          )}
          <section className="stack" aria-busy={historyBusy}>
            <h3>Saved NDVI history</h3>
            {historyBusy ? (
              <p role="status">Loading saved observations…</p>
            ) : historyError ? (
              <>
                <p role="alert">{historyError}</p>
                <button
                  className="link"
                  onClick={() => setRefresh((count) => count + 1)}
                >
                  Retry history
                </button>
              </>
            ) : !rows.length ? (
              <p>No observations saved for this boundary.</p>
            ) : (
              <>
                <Trend rows={rows.slice(0, PAGE_SIZE)} />
                <p>
                  Compare readings with similar usable coverage. Boundary
                  changes start a separate series.
                </p>
                <div className="scroll">
                  <table>
                    <thead>
                      <tr>
                        <th>Acquired (UTC)</th>
                        <th>Mean NDVI</th>
                        <th>Usable pixels</th>
                        <th>Map</th>
                      </tr>
                    </thead>
                    <tbody>
                      {rows.slice(0, PAGE_SIZE).map((row) => (
                        <tr key={row.id}>
                          <td>
                            {new Date(row.acquired_at)
                              .toISOString()
                              .slice(0, 16)
                              .replace("T", " ")}
                          </td>
                          <td>{row.ndvi?.toFixed(3) ?? "—"}</td>
                          <td>{fmt(row.clear_pct)}%</td>
                          <td>
                            <button
                              className="link"
                              onClick={() => setObservation(row)}
                              aria-label={"View map for " + row.acquired_at}
                            >
                              View map
                            </button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                {(offset > 0 || rows.length > PAGE_SIZE) && (
                  <div className="row">
                    <button
                      className="outline"
                      disabled={!offset}
                      onClick={() => setOffset(offset - PAGE_SIZE)}
                    >
                      Newer observations
                    </button>
                    <button
                      className="outline"
                      disabled={rows.length <= PAGE_SIZE}
                      onClick={() => setOffset(offset + PAGE_SIZE)}
                    >
                      Older observations
                    </button>
                  </div>
                )}
              </>
            )}
          </section>
        </>
      )}
    </section>
  );
}
