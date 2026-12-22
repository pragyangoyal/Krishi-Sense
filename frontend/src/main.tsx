import { useEffect, useState, useRef } from "react";
import { createRoot } from "react-dom/client";
import {
  FlaskConical,
  LayoutDashboard,
  MapPinned,
  Plus,
  ChevronDown,
  MapPin,
  SlidersHorizontal,
  LogIn,
  LogOut,
  Droplet,
  UserRound,
  ArrowRight,
  Trash2,
  PencilLine,
  Layers,
  Wheat,
  History,
} from "lucide-react";
import "@fontsource-variable/manrope/index.css";
import "@fontsource-variable/inter/index.css";
import {
  area,
  demo,
  demoWeek,
  payload,
  pct,
  fmt,
  stamp,
  api,
  type Farm,
  type Result,
  type Week,
} from "./domain";
import { FieldMap, colors } from "./Map";
import { Editor, Account, Modal } from "./Editor";
import { Comparison, Weather, Chart } from "./Insights";
import { Records, SaveRun } from "./Records";
import { SatellitePanel } from "./SatellitePanel";
import "./style.css";

type Page = "Overview" | "Simulation lab" | "My farms" | "Records";
const tabs = [LayoutDashboard, FlaskConical, MapPinned, History];
const pages: Page[] = ["Overview", "Simulation lab", "My farms", "Records"];
const blank: Farm = {
  ...demo,
  id: -1,
  name: "",
  zones: [{ ...demo.zones[0], crop: "", soil: "", stage: "", area_ha: 1 }],
};

function Dashboard({
  farm,
  index,
  select,
  lab,
  open,
  edit,
}: {
  farm: Farm;
  index: number;
  select: (i: number) => void;
  lab: boolean;
  open: () => void;
  edit: () => void;
}) {
  const [week, setWeek] = useState(() => demoWeek()),
    [weatherError, setWeatherError] = useState(""),
    [loading, setLoading] = useState(false);
  const [historyStart, setHistoryStart] = useState("");
  const [choice, setChoice] = useState("custom");
  const [dose, setDose] = useState(15),
    [delay, setDelay] = useState(3);
  const [response, setResponse] = useState<{
    key: string;
    result?: Result;
    error?: string;
  }>();
  const [retry, setRetry] = useState(0);
  const zone = farm.zones[index];
  const key = JSON.stringify(payload(zone, week.days, dose, delay));
  const forecast = useRef<AbortController | null>(null);
  useEffect(() => () => forecast.current?.abort(), []);
  useEffect(() => {
    const c = new AbortController();
    const t = setTimeout(
      () =>
        api<Result>("simulate", "POST", JSON.parse(key), c.signal)
          .then((result) => setResponse({ key, result }))
          .catch((e) => {
            if (!c.signal.aborted) setResponse({ key, error: e.message });
          }),
      100,
    );
    return () => {
      clearTimeout(t);
      c.abort();
    };
  }, [key, retry]);
  async function live() {
    const c = new AbortController();
    forecast.current = c;
    setLoading(true);
    setWeatherError("");
    try {
      setWeek(
        await api<Week>(
          "weather?latitude=" + farm.latitude + "&longitude=" + farm.longitude,
          "GET",
          undefined,
          c.signal,
        ),
      );
    } catch (e) {
      setWeatherError((e as Error).message);
    } finally {
      setLoading(false);
    }
  }
  async function historical() {
    if (!historyStart) return;
    const controller = new AbortController();
    forecast.current = controller;
    setLoading(true);
    setWeatherError("");
    try {
      setWeek(
        await api<Week>(
          "weather/history?latitude=" +
            farm.latitude +
            "&longitude=" +
            farm.longitude +
            "&start_date=" +
            encodeURIComponent(historyStart),
          "GET",
          undefined,
          controller.signal,
        ),
      );
    } catch (error) {
      setWeatherError((error as Error).message);
    } finally {
      setLoading(false);
    }
  }
  const result = response?.key === key ? response.result : undefined;
  const weather = (
    <Weather
      week={week}
      busy={loading}
      error={weatherError}
      sample={() => {
        forecast.current?.abort();
        setWeatherError("");
        setWeek(demoWeek());
      }}
      live={live}
      historical={historical}
      historyStart={historyStart}
      setHistoryStart={setHistoryStart}
    />
  );
  const props = { zone, week, dose, delay };
  const chart = result ? (
    <Chart
      {...props}
      choice={choice}
      setChoice={setChoice}
      lab={lab}
      result={result}
      open={open}
    />
  ) : (
    <section className="card pad">
      {response?.key === key && response.error ? (
        <p role="alert">
          {response.error}{" "}
          <button
            onClick={() => {
              setResponse(undefined);
              setRetry(retry + 1);
            }}
          >
            Try again
          </button>
        </p>
      ) : (
        "Calculating outlook…"
      )}
    </section>
  );
  return (
    <div className="grid">
      {!lab ? (
        <>
          <section className="card atlas">
            <FieldMap farm={farm} index={index} select={select} />
          </section>
          <section className="card pad zones">
            <div className="line">
              <h2>Zone conditions</h2>
              <button
                onClick={edit}
                aria-label="Edit zone inputs"
                title="Edit zone inputs"
              >
                <SlidersHorizontal size={18} />
              </button>
            </div>
            <p>Available water as a share of capacity</p>
            <div className="zone-list">
              {farm.zones.map((z, i) => (
                <button
                  className="zone"
                  key={i}
                  aria-pressed={i === index}
                  onClick={() => select(i)}
                >
                  <i style={{ background: colors[i % colors.length] }} />
                  <div className="grow">
                    <div className="line">
                      <b>{z.name}</b>
                      <strong>
                        <Droplet size={15} fill="#c9e5f7" />
                        {pct(z)}%
                      </strong>
                    </div>
                    <div className="line">
                      <small>
                        {z.crop} · {fmt(z.area_ha)} ha
                      </small>
                      <small>
                        {fmt(z.water_mm)} / {fmt(z.capacity_mm)} mm
                      </small>
                    </div>
                  </div>
                </button>
              ))}
            </div>
          </section>
          {chart}
          {weather}
          <SatellitePanel
            key={JSON.stringify([farm.id, index, zone.boundary])}
            farm={farm}
            index={index}
          />
        </>
      ) : (
        <>
          {chart}
          <section className="card pad stack">
            <h2>Simulation inputs</h2>
            <label>
              Zone
              <select value={index} onChange={(e) => select(+e.target.value)}>
                {farm.zones.map((z, i) => (
                  <option value={i} key={i}>
                    {z.name} · {z.crop}
                  </option>
                ))}
              </select>
            </label>
            <div className="row">
              <label className="grow">
                Dose (mm)
                <input
                  type="number"
                  min="0"
                  max="500"
                  value={dose}
                  onChange={(e) =>
                    setDose(Math.max(0, Math.min(500, +e.target.value)))
                  }
                />
              </label>
              <label className="grow">
                Custom day
                <select
                  value={delay}
                  onChange={(e) => {
                    setDelay(+e.target.value);
                    setChoice("custom");
                  }}
                >
                  {week.days.map((d, i) => (
                    <option key={d.date} value={i}>
                      {stamp(d.date)}
                    </option>
                  ))}
                </select>
              </label>
            </div>
            <p>
              {fmt(zone.water_mm)} mm available · {fmt(zone.capacity_mm)} mm
              capacity · {fmt(zone.area_ha)} ha · Kc {zone.kc}
            </p>
            <button className="link" onClick={edit}>
              <PencilLine size={16} /> Edit zone inputs
            </button>
          </section>
          {result && <Comparison {...props} result={result} />}
          {result && <SaveRun farm={farm} {...props} result={result} />}
          <section className="card atlas">
            <FieldMap farm={farm} index={index} select={select} />
          </section>
          {weather}
        </>
      )}
    </div>
  );
}

function App() {
  const [page, setPage] = useState<Page>("Overview"),
    [email, setEmail] = useState(""),
    [modal, setModal] = useState("");
  const [farms, setFarms] = useState<Farm[]>([]),
    [sample, setSample] = useState(demo),
    [id, setId] = useState(0),
    [index, select] = useState(0);
  const [edit, setEdit] = useState<Farm | null>(null),
    [remove, setRemove] = useState<Farm | null>(null),
    [error, setError] = useState("");
  const [ready, setReady] = useState(false);
  const [moreFarms, setMoreFarms] = useState(false);
  const [loadingFarms, setLoadingFarms] = useState(false);
  const farm = farms.find((f) => f.id === id) || sample;
  const lab = page === "Simulation lab";
  function go(next: Page) {
    setPage(next);
    window.scrollTo(0, 0);
  }
  function choose(id: number) {
    setId(id);
    select(0);
    setModal("");
    go("Overview");
  }
  async function signIn(mail: string) {
    setReady(false);
    setModal("");
    try {
      const records = await api<Farm[]>("farms?offset=0&limit=100");
      setFarms(records);
      setMoreFarms(records.length === 100);
      choose(records[0]?.id || 0);
      if (!records.length) go("My farms");
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setEmail(mail);
      setReady(true);
    }
  }
  async function loadFarms() {
    setLoadingFarms(true);
    try {
      const last = farms[farms.length - 1]?.id;
      if (!last) return;
      const next = await api<Farm[]>("farms?before_id=" + last + "&limit=100");
      setFarms((current) => [
        ...current,
        ...next.filter(
          (row) => !current.some((existing) => existing.id === row.id),
        ),
      ]);
      setMoreFarms(next.length === 100);
    } catch (error) {
      setError((error as Error).message);
    } finally {
      setLoadingFarms(false);
    }
  }
  useEffect(() => {
    api<{ email: string }>("auth/me")
      .then((u) => signIn(u.email))
      .catch((e) => {
        if (e.message !== "Please sign in.") setError(e.message);
      })
      .finally(() => setReady(true));
  }, []);
  async function logout() {
    try {
      await api("auth/logout", "POST");
      setEmail("");
      setFarms([]);
      setSample(demo);
      choose(0);
    } catch (e) {
      setModal("");
      setError((e as Error).message);
    }
  }
  async function save({ id, ...data }: Farm) {
    if (id === 0) setSample({ id, ...data });
    else {
      const updated = await api<Farm>(
        id < 0 ? "farms" : "farms/" + id,
        id < 0 ? "POST" : "PUT",
        data,
      );
      setFarms([updated, ...farms.filter((f) => f.id !== id)]);
      if (id < 0 || id !== farm.id || page === "My farms") choose(updated.id);
      else select(Math.min(index, updated.zones.length - 1));
    }
    setEdit(null);
  }
  async function destroy() {
    if (!remove) return;
    try {
      await api("farms/" + remove.id, "DELETE");
      setFarms(farms.filter((f) => f.id !== remove.id));
      if (remove.id === id) {
        setId(0);
        select(0);
      }
    } catch (e) {
      setError((e as Error).message);
    }
    setRemove(null);
  }
  const all = [...farms, sample];
  return (
    <>
      <header>
        <div className="shell bar">
          <button className="brand" onClick={() => go("Overview")}>
            <svg
              width="36"
              height="36"
              fill="none"
              viewBox="0 0 36 36"
              aria-hidden
            >
              <rect width="36" height="36" rx="11" fill="#15563e" />
              <path
                d="M9 27C11 19 19 13 27 10M17 18Q15 12 9 11Q8 17 17 18Z"
                stroke="#fff"
                strokeWidth="2.2"
                strokeLinecap="round"
              />
              <path d="M16 19Q16 6 29 7Q30 19 16 19" fill="#c5e98b" />
              <path
                d="M14 28Q17 22 27 21M20 29Q22 26 26 26"
                stroke="white"
                strokeWidth="2.1"
                strokeLinecap="round"
              />
            </svg>
            KrishiSense
          </button>
          <nav>
            {pages.map((p, i) => {
              const Icon = tabs[i];
              return (
                <button
                  key={p}
                  onClick={() => go(p)}
                  aria-current={page === p ? "page" : undefined}
                >
                  <Icon size={17} />
                  {p}
                </button>
              );
            })}
          </nav>
          <button
            disabled={!ready}
            className="outline account"
            onClick={() => setModal(email ? "account" : "login")}
          >
            {email ? (
              <>
                <UserRound />
                Account
              </>
            ) : (
              <>
                <LogIn />
                Sign in
              </>
            )}
          </button>
        </div>
      </header>
      <main className="shell">
        {error && (
          <p role="alert">
            {error} <button onClick={() => setError("")}>Dismiss</button>
          </p>
        )}
        {page === "Records" ? (
          <>
            <div className="heading">
              <div>
                <h1>Farm records</h1>
                <label>
                  Farm
                  <select
                    value={id}
                    onChange={(e) => {
                      setId(+e.target.value);
                      select(0);
                    }}
                  >
                    {all.map((f) => (
                      <option key={f.id} value={f.id}>
                        {f.name}
                      </option>
                    ))}
                  </select>
                </label>
              </div>
            </div>
            <Records key={farm.id} farm={farm} />
          </>
        ) : page === "My farms" ? (
          <>
            <div className="heading">
              <div>
                <h1>My farms</h1>
                <p>{email || "Sign in or create an account to save farms."}</p>
              </div>
              <button
                className="primary"
                disabled={!ready}
                onClick={() => (email ? setEdit(blank) : setModal("login"))}
              >
                <Plus /> Add farm
              </button>
            </div>
            <div className="stack">
              {all.map((f) => (
                <section className="card pad line wrap" key={f.id}>
                  <div>
                    <h2>
                      {f.name} {!f.id && <span className="badge">Demo</span>}
                    </h2>
                    <p>
                      {fmt(area(f))} ha · {f.zones.length} zones · {f.latitude},{" "}
                      {f.longitude}
                    </p>
                  </div>
                  <div className="row">
                    {!!f.id && (
                      <button
                        aria-label={"Delete " + f.name}
                        onClick={() => setRemove(f)}
                      >
                        <Trash2 />
                      </button>
                    )}
                    <button className="outline" onClick={() => setEdit(f)}>
                      Edit
                    </button>
                    <button className="primary" onClick={() => choose(f.id)}>
                      Open <ArrowRight />
                    </button>
                  </div>
                </section>
              ))}
              {moreFarms && (
                <button
                  className="outline"
                  disabled={loadingFarms}
                  onClick={loadFarms}
                >
                  {loadingFarms ? "Loading farms…" : "Load more farms"}
                </button>
              )}
            </div>
          </>
        ) : (
          <>
            <div className="heading">
              <div className="grow">
                <div className="row wrap">
                  <h1>
                    {lab ? (
                      "Simulation lab"
                    ) : (
                      <button
                        className="picker"
                        onClick={() => setModal("farms")}
                      >
                        {farm.name}
                        <ChevronDown size={22} />
                      </button>
                    )}
                  </h1>
                  {!id && <span className="badge">Demo farm</span>}
                </div>
                <div className="meta">
                  {lab ? (
                    <button onClick={() => setModal("farms")}>
                      {farm.name} <ChevronDown size={15} />
                    </button>
                  ) : (
                    <span>
                      <MapPin />
                      {!id
                        ? "Ludhiana, Punjab"
                        : farm.latitude + ", " + farm.longitude}
                    </span>
                  )}
                  <span>
                    <Wheat />
                    {fmt(area(farm))} ha
                  </span>
                  <span>
                    <Layers />
                    {farm.zones.length}{" "}
                    {farm.zones.length === 1 ? "zone" : "zones"}
                  </span>
                </div>
              </div>
              <div className="row actions">
                <button className="outline" onClick={() => setEdit(farm)}>
                  <PencilLine />
                  {!id ? "Edit inputs" : "Edit farm"}
                </button>
                <button
                  className="primary"
                  onClick={() => go(lab ? "Overview" : "Simulation lab")}
                >
                  {lab ? (
                    <>
                      <LayoutDashboard />
                      Overview
                    </>
                  ) : (
                    <>
                      <FlaskConical />
                      Run simulation
                    </>
                  )}
                </button>
              </div>
            </div>
            <Dashboard
              key={farm.id + "," + farm.latitude + "," + farm.longitude}
              farm={farm}
              index={index}
              select={select}
              lab={lab}
              open={() => go("Simulation lab")}
              edit={() => setEdit(farm)}
            />
          </>
        )}
        <footer>
          Research prototype · Simulated estimates are uncalibrated. Verify
          field conditions before making irrigation decisions.
        </footer>
      </main>
      {modal === "login" && (
        <Account done={signIn} close={() => setModal("")} />
      )}
      {modal === "account" && (
        <Modal title="Account" close={() => setModal("")}>
          <p>{email}</p>
          <button className="outline" onClick={logout}>
            <LogOut /> Sign out
          </button>
        </Modal>
      )}
      {modal === "farms" && (
        <Modal title="Choose a farm" close={() => setModal("")}>
          <div className="stack">
            {all.map((f) => (
              <button
                key={f.id}
                className="outline"
                onClick={() => choose(f.id)}
              >
                {f.name} {!f.id && "· Demo"}
              </button>
            ))}
            <button
              className="primary"
              onClick={() => {
                setModal("");
                go("My farms");
              }}
            >
              Manage farms
            </button>
          </div>
        </Modal>
      )}
      {edit && (
        <Editor
          initial={edit}
          zoneIndex={farm.id === edit.id ? index : 0}
          save={save}
          close={() => setEdit(null)}
        />
      )}
      {remove && (
        <Modal title="Delete farm?" close={() => setRemove(null)}>
          <p>
            This permanently deletes {remove.name}, its zones, historical
            records, saved simulations and satellite observations.
          </p>
          <button className="primary danger" onClick={destroy}>
            Delete farm
          </button>
        </Modal>
      )}
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
