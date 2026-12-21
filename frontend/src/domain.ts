export interface Zone {
  name: string;
  crop: string;
  stage: string;
  soil: string;
  area_ha: number;
  capacity_mm: number;
  water_mm: number;
  kc: number;
  boundary?: [number, number][] | null;
}
export interface Farm {
  id: number;
  name: string;
  latitude: number;
  longitude: number;
  zones: Zone[];
}
export type Day = {
  date: string;
  rain_mm: number;
  et0_mm: number;
  temp_c: number;
};
export type Week = {
  source: string;
  days: Day[];
  fetched_at?: string;
  timezone?: string;
};
export type Scenario = {
  id: string;
  water_mm: number[];
  daily_irrigation_mm: number[];
  daily_unmet_mm: number[];
  irrigation_mm: number;
  volume_m3: number;
  drainage_mm: number;
  unmet_mm: number;
};
export type Result = {
  model: string;
  scenarios: Scenario[];
  recommended_id: string;
  tied_ids: string[];
  explanation: string;
};
export function demoWeek(start = new Date()): Week {
  const base = Date.UTC(start.getFullYear(), start.getMonth(), start.getDate());
  return {
    source: "Sample",
    days: [29, 31, 32, 28, 26, 29, 30].map((temp_c, i) => ({
      date: new Date(base + i * 86400000).toISOString().slice(0, 10),
      temp_c,
      rain_mm: [0, 0, 0, 3, 6, 0, 0][i],
      et0_mm: [5, 5.5, 6, 4.5, 4, 5, 5.5][i],
    })),
  };
}
export const demo: Farm = {
  id: 0,
  name: "Green Valley Farm",
  latitude: 30.9,
  longitude: 75.85,
  zones: [
    {
      name: "Zone A",
      crop: "Wheat",
      stage: "Tillering",
      soil: "Loam",
      area_ha: 4.2,
      water_mm: 24,
      capacity_mm: 75,
      kc: 1.1,
    },
    {
      name: "Zone B",
      crop: "Maize",
      stage: "Vegetative",
      soil: "Clay loam",
      area_ha: 3.6,
      water_mm: 68,
      capacity_mm: 100,
      kc: 1,
    },
    {
      name: "Zone C",
      crop: "Mustard",
      stage: "Flowering",
      soil: "Sandy loam",
      area_ha: 2.7,
      water_mm: 36,
      capacity_mm: 75,
      kc: 1.05,
    },
  ],
};
export const pct = (z: Zone) => Math.round((z.water_mm / z.capacity_mm) * 100);
export const fmt = (n: number) => Number(n.toFixed(2)).toLocaleString("en-US");
export const area = (f: Farm) => f.zones.reduce((a, z) => a + z.area_ha, 0);
export const weekday = (s: string) =>
  new Date(s + "T12:00:00").toLocaleDateString("en-US", { weekday: "short" });
export const stamp = (s: string) =>
  new Date(s + "T12:00:00").toLocaleDateString("en-US", {
    month: "short",
    day: "numeric",
  });
export function payload(
  { area_ha, capacity_mm, water_mm, kc }: Zone,
  days: Day[],
  dose: number,
  delay: number,
) {
  return {
    area_ha,
    capacity_mm,
    water_mm,
    kc,
    days,
    dose_mm: dose,
    delay_days: delay,
  };
}
export async function api<T>(
  path: string,
  method = "GET",
  value?: unknown,
  signal?: AbortSignal,
): Promise<T> {
  const r = await fetch("/api/" + path, {
    method,
    signal,
    headers: value ? { "Content-Type": "application/json" } : {},
    body: JSON.stringify(value),
  });
  if (!r.ok) {
    const message = (await r.json().catch(() => ({}))).detail;
    throw new Error(
      typeof message === "string"
        ? message
        : "Request failed (" + r.status + "). Check the inputs or try again.",
    );
  }
  return r.status === 204 ? (undefined as T) : await r.json();
}
