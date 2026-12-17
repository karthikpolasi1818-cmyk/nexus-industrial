"use client";

import { useState } from "react";
import type { PointerEvent } from "react";

type Props = {
  values: number[];
  cycles?: number[];
  color?: string;
  label?: string;
  unit?: string;
  minY?: number;
  maxY?: number;
};

export default function TrendChart({
  values,
  cycles,
  color = "#53dfbd",
  label = "Signal history",
  unit = "",
  minY,
  maxY
}: Props) {

  const [range, setRange] = useState("all");
  const [hover, setHover] = useState<number | null>(null);

  const records = values.map((value, index) => ({
    value,
    cycle: cycles?.[index] ?? index + 1
  })).filter(record => Number.isFinite(record.value));

  const data =
    range === "all"
      ? records
      : records.slice(-Number(range));

  if (data.length === 0) {
    return <p className="sub">Waiting for telemetry.</p>;
  }

  const width = 640;
  const height = 220;
  const paddingLeft = 58;
  const paddingRight = 20;
  const paddingTop = 16;
  const paddingBottom = 30;

  const plotWidth = width - paddingLeft - paddingRight;
  const plotHeight = height - paddingTop - paddingBottom;

  const minimum = Math.min(...data.map(d => d.value));
  const maximum = Math.max(...data.map(d => d.value));

  const margin = Math.max(
    (maximum - minimum) * 0.1,
    0.0001
  );

  const lower = minY ?? minimum - margin;
  const upper = maxY ?? maximum + margin;
  const span = Math.max(upper - lower, 0.0001);

  const x = (index: number) =>
    paddingLeft +
    (index / Math.max(data.length - 1, 1)) * plotWidth;

  const y = (value: number) =>
    paddingTop +
    plotHeight -
    ((value - lower) / span) * plotHeight;

  const points = data
    .map((d, i) => `${x(i)},${y(d.value)}`)
    .join(" ");

  const selectedIndex = Math.min(
    Math.max(hover ?? data.length - 1, 0),
    data.length - 1
  );

  const selected = data[selectedIndex];

  function format(value: number) {
    return value.toFixed(
      Math.abs(value) >= 100 ? 1 : 2
    );
  }

  function pointerMove(
    event: PointerEvent<SVGSVGElement>
  ) {
    const svg = event.currentTarget;
    const matrix = svg.getScreenCTM();

    if (!matrix) return;

    const point = svg.createSVGPoint();

    point.x = event.clientX;
    point.y = event.clientY;

    const local = point.matrixTransform(matrix.inverse());

    const index = Math.round(
      ((local.x - paddingLeft) / plotWidth) *
      Math.max(data.length - 1, 1)
    );

    setHover(
      Math.min(
        Math.max(index, 0),
        data.length - 1
      )
    );
  }

  return (
    <div className="advanced-chart">

      <div className="chart-top">

        <div>
          <strong>{label}</strong>

          <div className="chart-reading" style={{ color }}>
            {format(selected.value)} {unit}
          </div>

          <span className="sub">
            Cycle {selected.cycle}
          </span>
        </div>

        <select
          value={range}
          onChange={event => {
            setRange(event.target.value);
            setHover(null);
          }}
          aria-label="Chart history range"
        >
          <option value="25">Last 25 readings</option>
          <option value="50">Last 50 readings</option>
          <option value="100">Last 100 readings</option>
          <option value="all">Available history</option>
        </select>

      </div>

      <svg
        width="100%"
        viewBox={`0 0 ${width} ${height}`}
        role="img"
        aria-label={`${label} trend`}
        onPointerMove={pointerMove}
        onPointerLeave={() => setHover(null)}
        tabIndex={0}
        onKeyDown={event => {

          if (event.key === "ArrowLeft") {
            event.preventDefault();
            setHover(Math.max(0, selectedIndex - 1));
          }

          if (event.key === "ArrowRight") {
            event.preventDefault();
            setHover(
              Math.min(
                data.length - 1,
                selectedIndex + 1
              )
            );
          }
        }}
      >

        {[0, 1, 2, 3, 4].map(index => {

          const value = lower + span * index / 4;
          const lineY = y(value);

          return (
            <g key={index}>
              <line
                x1={paddingLeft}
                x2={width - paddingRight}
                y1={lineY}
                y2={lineY}
                stroke="#294353"
                strokeDasharray="4 5"
              />

              <text
                x={paddingLeft - 8}
                y={lineY + 4}
                fill="#8fa7b8"
                fontSize="10"
                textAnchor="end"
              >
                {format(value)}
              </text>
            </g>
          );
        })}

        <polyline
          points={points}
          fill="none"
          stroke={color}
          strokeWidth="2.4"
          strokeLinejoin="round"
          strokeLinecap="round"
          vectorEffect="non-scaling-stroke"
        />

        <line
          x1={x(selectedIndex)}
          x2={x(selectedIndex)}
          y1={paddingTop}
          y2={height - paddingBottom}
          stroke="#a9c3d1"
          strokeDasharray="4 4"
        />

        <circle
          cx={x(selectedIndex)}
          cy={y(selected.value)}
          r="4.5"
          fill={color}
          stroke="#e3f1f5"
          strokeWidth="1.5"
        />

        {Array.from(
          { length: Math.min(5, data.length) },
          (_, index) => Math.round(
            index * (data.length - 1) /
            Math.max(Math.min(5, data.length) - 1, 1)
          )
        ).map(index => (
          <text
            key={index}
            x={x(index)}
            y={height - 8}
            textAnchor="middle"
            fill="#8fa7b8"
            fontSize="10"
          >
            {data[index].cycle}
          </text>
        ))}

      </svg>

      <div className="chart-statistics">
        <div>
          <span>Minimum</span>
          <strong>{format(minimum)}</strong>
        </div>
        <div>
          <span>Maximum</span>
          <strong>{format(maximum)}</strong>
        </div>
        <div>
          <span>Latest</span>
          <strong>
            {format(data[data.length - 1].value)}
          </strong>
        </div>
        <div>
          <span>Readings</span>
          <strong>{data.length}</strong>
        </div>
      </div>

    </div>
  );
}
