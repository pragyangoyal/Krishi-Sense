import {
  useState,
  type FormEvent,
  useRef,
  useEffect,
  type ReactNode,
} from "react";
import { X, Plus, Trash2, MapPinned, Undo2 } from "lucide-react";
import { api, demo, type Zone, type Farm } from "./domain";
import { GeoMap } from "./Map";

export function Modal({
  title,
  close,
  children,
  wide = false,
}: {
  title: string;
  close: () => void;
  children: ReactNode;
  wide?: boolean;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    ref.current?.showModal();
  }, []);
  return (
    <dialog ref={ref} onCancel={close} className={wide ? "wide" : ""}>
      <div className="line">
        <h2>{title}</h2>
        <button aria-label="Close" onClick={close}>
          <X />
        </button>
      </div>
      {children}
    </dialog>
  );
}
export function Account({
  done,
  close,
}: {
  done: (email: string) => void;
  close: () => void;
}) {
  const [join, setJoin] = useState(false),
    [error, setError] = useState(""),
    [busy, setBusy] = useState(false);
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setBusy(true);
    try {
      const { email } = await api<{ email: string }>(
        join ? "auth/register" : "auth/login",
        "POST",
        Object.fromEntries(new FormData(e.currentTarget)),
      );
      done(email);
    } catch (e) {
      setError((e as Error).message);
      setBusy(false);
    }
  }
  return (
    <Modal title={join ? "Create account" : "Sign in"} close={close}>
      <p>Save your own farms and zone settings on this server.</p>
      <form onSubmit={submit} className="stack">
        <label>
          Email
          <input required type="email" name="email" autoComplete="username" />
        </label>
        <label>
          Password
          <input
            required
            minLength={8}
            maxLength={128}
            type="password"
            name="password"
            placeholder="At least 8 characters"
            autoComplete={join ? "new-password" : "current-password"}
          />
        </label>
        {error && <p role="alert">{error}</p>}
        <button className="primary" disabled={busy}>
          {join ? "Create account" : "Sign in"}
        </button>
        <button
          type="button"
          className="link"
          onClick={() => {
            setJoin(!join);
            setError("");
          }}
        >
          {join ? "Already registered? Sign in" : "New here? Create account"}
        </button>
      </form>
    </Modal>
  );
}

export function Editor({
  initial,
  zoneIndex,
  save,
  close,
}: {
  initial: Farm;
  zoneIndex: number;
  save: (f: Farm) => Promise<void>;
  close: () => void;
}) {
  const [farm, setFarm] = useState(initial),
    [idx, setIdx] = useState(zoneIndex),
    [error, setError] = useState(""),
    [busy, setBusy] = useState(false);
  const [mode, setMode] = useState<"pin" | "draw" | null>(null);
  const sample = farm.id === 0;
  const z = farm.zones[idx];
  const patch = (v: Partial<Zone>) =>
    setFarm({
      ...farm,
      zones: farm.zones.map((old, i) => (i === idx ? { ...old, ...v } : old)),
    });
  function point(p: [number, number]) {
    if (mode === "pin")
      setFarm({
        ...farm,
        latitude: +p[1].toFixed(6),
        longitude: +p[0].toFixed(6),
      });
    if (mode === "draw") patch({ boundary: [...(z.boundary || []), p] });
  }
  function add() {
    const next = {
      ...demo.zones[0],
      name: "Zone " + (farm.zones.length + 1),
      crop: "",
      stage: "",
      soil: "",
      area_ha: 1,
    };
    setFarm({ ...farm, zones: [...farm.zones, next] });
    setIdx(farm.zones.length);
  }
  async function submit(e: FormEvent) {
    e.preventDefault();
    const invalid = farm.zones.findIndex(
      (x) =>
        ![x.name, x.crop, x.stage, x.soil].every((s) => s.trim()) ||
        ![x.area_ha, x.kc, x.water_mm, x.capacity_mm].every(Number.isFinite) ||
        x.water_mm > x.capacity_mm ||
        x.water_mm < 0 ||
        x.capacity_mm <= 0 ||
        x.capacity_mm > 5000 ||
        x.kc <= 0 ||
        x.kc > 3 ||
        x.area_ha <= 0 ||
        x.area_ha > 1000000 ||
        (x.boundary && x.boundary.length < 3),
    );
    if (invalid >= 0) {
      setIdx(invalid);
      setError(
        "Check the zone fields, capacity and boundary. A polygon needs at least three points.",
      );
      return;
    }
    if (
      new Set(farm.zones.map((x) => x.name.trim().toLowerCase())).size !==
      farm.zones.length
    ) {
      setError("Use a distinct name for each zone.");
      return;
    }
    setBusy(true);
    try {
      await save(farm);
    } catch (e) {
      setError((e as Error).message);
      setBusy(false);
    }
  }
  return (
    <Modal
      title={
        sample ? "Edit sample inputs" : farm.id < 0 ? "Add farm" : "Edit farm"
      }
      close={close}
      wide
    >
      <form className="stack" onSubmit={submit}>
        {sample ? (
          <p>
            Sample changes last until you reload. Create a farm to save your own
            values.
          </p>
        ) : (
          <>
            <div className="fields">
              <label>
                Farm name
                <input
                  required
                  value={farm.name}
                  maxLength={80}
                  onChange={(e) => setFarm({ ...farm, name: e.target.value })}
                />
              </label>
              {(["latitude", "longitude"] as const).map((k, i) => (
                <label key={k}>
                  {i ? "Longitude" : "Latitude"}
                  <input
                    required
                    type="number"
                    step="any"
                    min={i ? -180 : -90}
                    max={i ? 180 : 90}
                    defaultValue={farm[k]}
                    key={mode === "pin" ? farm[k] : k}
                    readOnly={mode === "pin"}
                    onChange={(e) =>
                      setFarm({ ...farm, [k]: Number(e.target.value) })
                    }
                  />
                </label>
              ))}
            </div>
            <p>
              Starting coordinates and water inputs are examples. Replace them
              with your estimates. The map uses OpenStreetMap tiles.
            </p>
          </>
        )}
        <div className="row">
          <label className="grow">
            Zone
            <select value={idx} onChange={(e) => setIdx(+e.target.value)}>
              {farm.zones.map((s, i) => (
                <option key={i} value={i}>
                  {s.name || "Unnamed zone"}
                </option>
              ))}
            </select>
          </label>
          {!sample && (
            <>
              <button
                type="button"
                className="outline"
                onClick={add}
                disabled={farm.zones.length >= 100}
              >
                <Plus /> Add zone
              </button>
              <button
                type="button"
                aria-label="Remove zone"
                disabled={farm.zones.length === 1}
                onClick={() => {
                  setFarm({
                    ...farm,
                    zones: farm.zones.filter((_, i) => i !== idx),
                  });
                  setIdx(Math.max(idx - 1, 0));
                }}
              >
                <Trash2 />
              </button>
            </>
          )}
        </div>
        <div key={idx + "-" + farm.zones.length} className="fields">
          {(["name", "crop", "stage", "soil"] as const).map((k, i) => (
            <label key={k}>
              {["Zone name", "Crop", "Growth stage", "Soil"][i]}
              <input
                maxLength={80}
                required
                disabled={sample && k === "name"}
                value={z[k]}
                onChange={(e) => patch({ [k]: e.target.value })}
              />
            </label>
          ))}
          {(["area_ha", "capacity_mm", "water_mm", "kc"] as const).map(
            (k, i) => (
              <label key={k}>
                {
                  [
                    "Area (ha)",
                    "Capacity (mm)",
                    "Available water (mm)",
                    "Crop coefficient (Kc)",
                  ][i]
                }
                {i === 0 && z.boundary ? (
                  <input disabled value="Calculated on save" />
                ) : (
                  <input
                    type="number"
                    required
                    step="any"
                    min={i === 2 ? 0 : 0.000001}
                    max={[1000000, 5000, z.capacity_mm, 3][i]}
                    defaultValue={Number.isFinite(z[k]) ? z[k] : ""}
                    onChange={(e) => patch({ [k]: e.target.valueAsNumber })}
                  />
                )}
              </label>
            ),
          )}
        </div>
        <p>
          Capacity is the total plant-available water in the root zone. Set Kc
          yourself for each crop and stage.
        </p>
        {!sample && (
          <>
            <div className="row wrap">
              <button
                type="button"
                className="outline"
                aria-pressed={mode === "pin"}
                onClick={() => setMode(mode === "pin" ? null : "pin")}
              >
                <MapPinned /> Place farm pin
              </button>
              <button
                type="button"
                className="outline"
                aria-pressed={mode === "draw"}
                onClick={() => setMode(mode === "draw" ? null : "draw")}
              >
                Draw boundary
              </button>
              {z.boundary && (
                <>
                  <button
                    type="button"
                    onClick={() =>
                      patch({
                        boundary:
                          z.boundary!.length > 1
                            ? z.boundary!.slice(0, -1)
                            : null,
                      })
                    }
                  >
                    <Undo2 /> Undo
                  </button>
                  <button
                    type="button"
                    onClick={() => patch({ boundary: null })}
                  >
                    Clear shape
                  </button>
                </>
              )}
            </div>
            {mode && (
              <>
                <p>
                  {mode === "pin"
                    ? "Click to move the forecast location."
                    : "Click at least three corners in order. The shape closes automatically. The mapped area replaces manual area on save."}
                </p>
                <GeoMap
                  key={mode}
                  farm={farm}
                  index={idx}
                  select={setIdx}
                  onPoint={point}
                />
              </>
            )}
          </>
        )}
        {error && <p role="alert">{error}</p>}
        <button disabled={busy} className="primary">
          {sample ? "Apply inputs" : "Save farm"}
        </button>
      </form>
    </Modal>
  );
}
