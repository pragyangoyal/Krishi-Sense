import { useEffect, useRef, useState } from "react";
import { Satellite } from "lucide-react";
import { api, fmt, type Farm } from "./domain";

interface Observation {
  scene_id: string;
  source: string;
  acquired_at: string;
  cloud_pct: number | null;
  ndvi: number | null;
  clear_pixels: number;
  total_pixels: number;
  clear_pct: number;
}

export function SatellitePanel({ farm, index }: { farm: Farm; index: number }) {
  const zone = farm.zones[index];
  const today = new Date().toISOString().slice(0, 10);
  const [end, setEnd] = useState(today);
  const [observation, setObservation] = useState<Observation>();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const request = useRef<AbortController | null>(null);
  useEffect(() => () => request.current?.abort(), []);
  async function lookup(date: string) {
    const controller = new AbortController();
    request.current = controller;
    setBusy(true);
    setError("");
    setObservation(undefined);
    setEnd(date);
    try {
      const value = await api<Observation>(
        "farms/" +
          farm.id +
          "/zones/" +
          index +
          "/ndvi?end_date=" +
          encodeURIComponent(date),
        "GET",
        undefined,
        controller.signal,
      );
      setObservation(value);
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
            This lookup shares the zone location with the imagery provider.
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
              {busy ? "Reading imagery…" : "Find observation"}
            </button>
          </form>
          {error && <p role="alert">{error}</p>}
          {observation && (
            <div className="stack">
              <div>
                <h3>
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
        </>
      )}
    </section>
  );
}
