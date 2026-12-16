"use client";

/**
 * Minimal SVG line chart for indicator history (WORLDOS.md §4.9: line charts
 * for temporal trends, always with units and time ranges). Deliberately
 * dependency-free; points arrive chronologically from the series API and
 * are never interpolated across gaps in the source data.
 */

export interface ChartPoint {
  label: string;
  value: number;
}

const WIDTH = 720;
const HEIGHT = 240;
const PAD = { left: 56, right: 16, top: 16, bottom: 36 };

export function formatValue(value: number): string {
  return new Intl.NumberFormat(undefined, { maximumFractionDigits: 2 }).format(value);
}

function formatAxis(value: number): string {
  return new Intl.NumberFormat(undefined, {
    notation: "compact",
    maximumFractionDigits: 1,
  }).format(value);
}

export interface ChartBandPoint {
  label: string;
  minimum: number;
  maximum: number;
}

export function LineChart({
  points,
  unit,
  comparePoints,
  band,
}: {
  points: ChartPoint[];
  unit: string;
  comparePoints?: ChartPoint[];
  band?: ChartBandPoint[];
}) {
  if (points.length === 0) {
    return (
      <p className="text-sm text-text-secondary">
        No observations recorded for this variable in the selected region yet.
      </p>
    );
  }

  const values = [
    ...points.map((point) => point.value),
    ...(comparePoints ?? []).map((point) => point.value),
    ...(band ?? []).flatMap((point) => [point.minimum, point.maximum]),
  ];
  const rawMin = Math.min(...values);
  const rawMax = Math.max(...values);
  const span = rawMax - rawMin || Math.abs(rawMax) || 1;
  const min = rawMin - span * 0.1;
  const max = rawMax + span * 0.1;

  const innerWidth = WIDTH - PAD.left - PAD.right;
  const innerHeight = HEIGHT - PAD.top - PAD.bottom;

  const xFor = (index: number) =>
    PAD.left + (points.length === 1 ? innerWidth / 2 : (index / (points.length - 1)) * innerWidth);
  const yFor = (value: number) => PAD.top + ((max - value) / (max - min)) * innerHeight;

  const polyline = points
    .map((point, index) => `${xFor(index)},${yFor(point.value)}`)
    .join(" ");

  const gridValues = [min + (max - min) * 0.25, (min + max) / 2, max - (max - min) * 0.25];

  return (
    <figure>
      <svg
        viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
        role="img"
        aria-label={`Line chart of ${points.length} observations in ${unit}`}
        className="w-full"
      >
        {gridValues.map((value) => (
          <g key={value}>
            <line
              x1={PAD.left}
              x2={WIDTH - PAD.right}
              y1={yFor(value)}
              y2={yFor(value)}
              stroke="#29394D"
              strokeDasharray="3 4"
            />
            <text x={PAD.left - 8} y={yFor(value) + 4} textAnchor="end" fontSize="11" fill="#98A9BC" fontFamily="monospace">
              {formatAxis(value)}
            </text>
          </g>
        ))}
        {band && band.length > 0 && (
          <polygon
            points={[
              ...band.map(
                (point) =>
                  `${xFor(Math.max(0, points.findIndex((p) => p.label === point.label)))},${yFor(point.minimum)}`,
              ),
              ...[...band]
                .reverse()
                .map(
                  (point) =>
                    `${xFor(Math.max(0, points.findIndex((p) => p.label === point.label)))},${yFor(point.maximum)}`,
                ),
            ].join(" ")}
            fill="#38D9E6"
            opacity="0.14"
            stroke="none"
          />
        )}
        <polyline points={polyline} fill="none" stroke="#38D9E6" strokeWidth="2" />
        {comparePoints && comparePoints.length > 0 && (
          <polyline
            points={comparePoints
              .map(
                (point) =>
                  `${xFor(Math.max(0, points.findIndex((p) => p.label === point.label)))},${yFor(point.value)}`,
              )
              .join(" ")}
            fill="none"
            stroke="#E9B44C"
            strokeWidth="2"
            strokeDasharray="5 4"
          />
        )}
        {points.map((point, index) => (
          <circle
            key={`${point.label}-${index}`}
            cx={xFor(index)}
            cy={yFor(point.value)}
            r="3.5"
            fill="#4C9AFF"
            stroke="#080D16"
          >
            <title>{`${point.label}: ${formatValue(point.value)} ${unit}`}</title>
          </circle>
        ))}
        <text x={PAD.left} y={HEIGHT - 10} fontSize="11" fill="#98A9BC" fontFamily="monospace">
          {points[0].label}
        </text>
        <text
          x={WIDTH - PAD.right}
          y={HEIGHT - 10}
          textAnchor="end"
          fontSize="11"
          fill="#98A9BC"
          fontFamily="monospace"
        >
          {points[points.length - 1].label}
        </text>
        <text x={PAD.left - 8} y={PAD.top - 4} textAnchor="end" fontSize="11" fill="#98A9BC" fontFamily="monospace">
          {unit}
        </text>
      </svg>
      <figcaption className="mt-1 font-mono text-xs text-text-secondary">
        {points.length} observation{points.length === 1 ? "" : "s"} · {points[0].label} →{" "}
        {points[points.length - 1].label} · hover points for exact values
        {comparePoints && comparePoints.length > 0
          ? " · amber dashed = observed comparator"
          : ""}
        {band && band.length > 0 ? " · shaded band = parameter-sensitivity range" : ""}
      </figcaption>
    </figure>
  );
}
