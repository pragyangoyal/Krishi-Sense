import { useEffect, useRef, useState } from "react";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import { Layers, Maximize, Minus, Plus, Navigation } from "lucide-react";
import { type Farm, pct } from "./domain";

export const colors = ["#d98a20", "#26855e", "#4696bd", "#996db1", "#af5a46"];
const plots = [
  "130,92 344,51 388,282 183,325",
  "350,50 618,40 652,160 376,182",
  "377,188 653,166 690,294 401,337",
];
const centers = [
  [260, 180],
  [505, 106],
  [528, 244],
];
const crops = ["#dba437", "#4a9a53", "#65a1a0"];

// A fictional plan of the three demo plots. No online tiles or imagery.
function Landscape({
  index,
  select,
}: {
  index: number;
  select: (n: number) => void;
}) {
  const [zoom, setZoom] = useState(1);
  const [x, y] = centers[index];
  const seed = (i: number) => Math.sin(i * 241.734) ** 2;
  return (
    <div className="landscape">
      <svg
        viewBox="0 0 800 380"
        preserveAspectRatio="none"
        width="100%"
        height="100%"
      >
        <defs>
          <filter id="grain">
            <feTurbulence
              type="fractalNoise"
              baseFrequency=".52"
              numOctaves="3"
              stitchTiles="stitch"
            />
          </filter>
          {[0, 1, 2, 3].map((i) => (
            <pattern
              key={i}
              id={"rows" + i}
              width={4 + i}
              height="8"
              patternUnits="userSpaceOnUse"
              patternTransform={"rotate(" + [-10, 79, -14, 45][i] + ")"}
            >
              <rect width="1.9" height="8" fill="#273b0b" opacity=".22" />
              <rect x="2" width=".9" height="8" fill="#fffea8" opacity=".28" />
            </pattern>
          ))}
          <radialGradient id="tree" cx="35%" cy="32%" r="62%">
            <stop stopColor="#9da843" />
            <stop offset=".55" stopColor="#55722d" />
            <stop offset="1" stopColor="#254520" />
          </radialGradient>
          <filter id="shadow">
            <feDropShadow dx="3" dy="4" stdDeviation="2" floodOpacity=".42" />
          </filter>
        </defs>
        <g
          transform={`translate(${(400 - x) * (zoom - 1)} ${(190 - y) * (zoom - 1)}) translate(400 190) scale(${zoom}) translate(-400 -190)`}
        >
          <rect x="-350" y="-250" width="1600" height="950" fill="#ae9c67" />
          <g transform="rotate(-12 400 190)">
            {Array.from({ length: 54 }, (_, i) => (
              <g
                key={i}
                transform={`translate(${(i % 9) * 178 - 350} ${Math.floor(i / 9) * 124 - 190})`}
              >
                <rect
                  width="174"
                  height="119"
                  fill={
                    [
                      "#758342",
                      "#aabc5c",
                      "#8c813e",
                      "#5f8039",
                      "#b2b268",
                      "#96a257",
                      "#c9b778",
                    ][(i * 13) % 7]
                  }
                />
                <rect
                  width="174"
                  height="119"
                  fill={"url(#rows" + (i % 4) + ")"}
                />
              </g>
            ))}
          </g>
          <path
            d="M-100 91L88 70 163 368 384 318 395 367 746 311 668 -30"
            fill="none"
            stroke="#e0cb99"
            strokeWidth="12"
          />
          <path
            d="M0 106L347 37 630 26 711 315 396 355 390 296 0 380Z"
            fill="#737f3f"
          />
          <path
            d="M-20 115L345 44 626 33 701 303 401 348 392 289 0 365M347 44L395 292M372 185L661 162"
            stroke="#cab477"
            strokeWidth="7"
            fill="none"
          />
          <path
            d="M731 -80 Q683 44 778 159 T747 520"
            stroke="#46572d"
            strokeWidth="49"
            fill="none"
          />
          <path
            d="M731 -80 Q683 44 778 159 T747 520"
            stroke="#87b4ac"
            strokeWidth="32"
            fill="none"
          />
          {plots.map((points, i) => (
            <g key={i} onClick={() => select(i)} className="plot">
              <polygon
                points={points}
                fill={crops[i]}
                stroke="white"
                strokeWidth={i === index ? 5 : 2.5}
              />
              <polygon points={points} fill={"url(#rows" + i + ")"} />
              {i === index && (
                <polygon
                  points={points}
                  fill="none"
                  stroke="white"
                  strokeWidth="1.5"
                  strokeDasharray="6 4"
                  transform={`translate(${centers[i][0] * 0.055} ${centers[i][1] * 0.055}) scale(.945)`}
                />
              )}
            </g>
          ))}
          <g filter="url(#shadow)">
            {Array.from({ length: 210 }, (_, i) => {
              const t = seed(i * 3),
                j = seed(i + 5) * 20;
              const [a, b] =
                i < 70
                  ? [92 + t * 555, 78 - Math.min(51, t * 106) - j]
                  : i < 121
                    ? [102 + t * 60 - j, 84 + t * 266]
                    : i < 172
                      ? [646 + t * 74 + j, 25 + t * 280]
                      : [155 + t * 219, 343 - t * 45 + j];
              return (
                <circle
                  key={i}
                  cx={a}
                  cy={b}
                  r={3 + seed(i + 2) * 7}
                  fill="url(#tree)"
                />
              );
            })}
            <g transform="translate(42 213) rotate(-12)">
              <rect width="43" height="25" fill="#efe1c2" />
              <rect width="43" height="13" fill="#a06441" />
              <rect x="14" y="32" width="21" height="19" fill="#e3dec3" />
            </g>
          </g>
          <rect
            x="-300"
            y="-200"
            width="1400"
            height="900"
            filter="url(#grain)"
            opacity=".34"
            pointerEvents="none"
            style={{ mixBlendMode: "multiply" }}
          />
        </g>
      </svg>
      {centers.map(([a, b], i) => (
        <button
          key={i}
          onClick={() => select(i)}
          aria-pressed={i === index}
          className="plot-tag"
          style={{
            left: (400 + (a - 400) * zoom + (400 - x) * (zoom - 1)) / 8 + "%",
            top: (190 + (b - 190) * zoom + (190 - y) * (zoom - 1)) / 3.8 + "%",
          }}
        >
          <i style={{ background: colors[i] }} />
          Zone {String.fromCharCode(65 + i)}
        </button>
      ))}
      <div className="map-title">
        <Layers size={16} /> Zone map
      </div>
      <span className="north">
        <Navigation size={17} fill="currentColor" />N
      </span>
      <div className="zoom">
        <button
          aria-label="Zoom in"
          disabled={zoom >= 1.6}
          onClick={() => setZoom(Math.min(1.6, zoom + 0.3))}
        >
          <Plus size={16} />
        </button>
        <button
          aria-label="Zoom out"
          disabled={zoom <= 1}
          onClick={() => setZoom(Math.max(1, zoom - 0.3))}
        >
          <Minus size={16} />
        </button>
        <button aria-label="Fit zones" onClick={() => setZoom(1)}>
          <Maximize size={16} />
        </button>
      </div>
      <small>Illustrative map</small>
    </div>
  );
}

type Props = {
  farm: Farm;
  index: number;
  select: (i: number) => void;
  onPoint?: (p: [number, number]) => void;
};
export function GeoMap(props: Props) {
  const { farm, index, onPoint } = props;
  const host = useRef<HTMLDivElement>(null);
  const map = useRef<L.Map | null>(null);
  const latest = useRef(props);
  latest.current = props;
  const [offline, setOffline] = useState(false);
  useEffect(() => {
    const m = L.map(host.current!, {
      scrollWheelZoom: false,
      attributionControl: true,
      zoomAnimation: false,
      fadeAnimation: false,
    }).setView([farm.latitude, farm.longitude], 16);
    map.current = m;
    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 19,
      attribution:
        '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
    })
      .on("tileerror", () => setOffline(true))
      .addTo(m);
    m.on("click", (e) =>
      latest.current.onPoint?.([e.latlng.lng, e.latlng.lat]),
    );
    const points = farm.zones.flatMap((z) =>
      (z.boundary || []).map(([x, y]) => L.latLng(y, x)),
    );
    if (points.length >= 3)
      m.fitBounds(L.latLngBounds(points), {
        padding: [30, 30],
        maxZoom: 18,
        animate: false,
      });
    const observer = new ResizeObserver(() => m.invalidateSize());
    observer.observe(host.current!);
    return () => {
      observer.disconnect();
      m.stop();
      m.remove();
    };
  }, []);
  useEffect(() => {
    const m = map.current!,
      layers = L.layerGroup().addTo(m);
    L.circleMarker([farm.latitude, farm.longitude], {
      radius: 5,
      fillOpacity: 1,
      fillColor: "#133a2c",
      color: "#fff",
    }).addTo(layers);
    farm.zones.forEach((z, i) => {
      if (!z.boundary?.length) return;
      const pts = z.boundary.map(([x, y]) => L.latLng(y, x));
      const shape = L.polygon(pts, {
        color: colors[i % colors.length],
        weight: i === index ? 4 : 2,
        fillOpacity: i === index ? 0.5 : 0.24,
        interactive: !onPoint,
      }).addTo(layers);
      const label = document.createElement("span");
      label.textContent = z.name + " · " + pct(z) + "%";
      if (!onPoint)
        shape
          .bindTooltip(label, { permanent: true, direction: "center" })
          .on("click", () => latest.current.select(i));
      else if (i === index)
        pts.forEach((pt) =>
          L.circleMarker(pt, {
            radius: 3,
            color: "#134b37",
            interactive: false,
          }).addTo(layers),
        );
    });
    return () => {
      layers.remove();
    };
  }, [farm, index, onPoint]);
  return (
    <div className="geo">
      <div ref={host} className="tiles" />
      {!offline && !onPoint && !farm.zones[index].boundary && (
        <span className="tile-warning">
          Farm pin · Selected zone has no boundary
        </span>
      )}
      {offline && (
        <span className="tile-warning">Some map tiles unavailable</span>
      )}
    </div>
  );
}
export function FieldMap(p: Props) {
  return p.farm.id === 0 ? <Landscape {...p} /> : <GeoMap {...p} />;
}
