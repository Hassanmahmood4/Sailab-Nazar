"use client";

import {
  Bar,
  BarChart,
  Cell,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { Prediction, RainSource } from "@/lib/risk";

const AXIS = "var(--color-ink-soft)";

const SOURCE_TEXT: Record<RainSource, string> = {
  recorded: "recorded (CHIRPS satellite rainfall)",
  weather: "weather service (Open-Meteo)",
  typical: "typical for these dates, 2015–2025",
};

/** Heading and subtitle from what the days are made of. */
function describe(rows: Prediction["rainfall"]) {
  const used = new Set(rows.map((r) => r.source));
  const only = used.size === 1 ? [...used][0] : null;
  if (only === "typical") {
    return { title: "Typical rainfall", sub: "mm per day · average for these dates, 2015–2025 · not a live forecast" };
  }
  const past = rows.filter((r) => !r.ahead).map((r) => r.source);
  const ahead = rows.filter((r) => r.ahead).map((r) => r.source);
  const word = (s: RainSource[]) =>
    s.every((x) => x === "recorded") ? "recorded" : s.some((x) => x === "typical") ? "partly typical" : "observed";
  const aheadWord = ahead.every((x) => x === "recorded")
    ? "recorded"
    : ahead.some((x) => x === "typical")
      ? "typical where no forecast"
      : "forecast";
  return {
    title: "Rainfall",
    sub: `mm per day · week before: ${word(past)} · window: ${aheadWord}`,
  };
}

function label(day: string) {
  return new Date(`${day}T00:00:00Z`).toLocaleDateString("en-GB", {
    day: "numeric",
    month: "short",
    timeZone: "UTC",
  });
}

export function RainfallTrend({
  data,
  districtName,
}: {
  data: Prediction["rainfall"];
  districtName: string;
}) {
  const rows = data.map((d) => ({ ...d, label: label(d.day) }));
  const firstAhead = rows.find((r) => r.ahead)?.label;
  const peak = Math.max(...rows.map((r) => r.mm));
  const { title, sub } = describe(data);

  return (
    <section className="rounded-[12px] border border-rule bg-bone-raised">
      <div className="flex flex-wrap items-baseline justify-between gap-2 border-b border-rule px-5 py-4">
        <h3 className="text-[0.9375rem] font-bold tracking-tight">
          {title}, {districtName}
        </h3>
        <p className="mark">{sub}</p>
      </div>

      <div className="px-2 py-5 sm:px-4">
        <div className="h-[220px] w-full">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={rows} margin={{ top: 4, right: 8, bottom: 0, left: -14 }}>
              <XAxis
                dataKey="label"
                tick={{
                  fill: AXIS,
                  fontSize: 10,
                  fontFamily: "var(--font-martian)",
                }}
                tickLine={false}
                axisLine={{ stroke: "var(--color-rule)" }}
                interval="preserveStartEnd"
                minTickGap={12}
              />
              <YAxis
                width={52}
                tick={{
                  fill: AXIS,
                  fontSize: 10,
                  fontFamily: "var(--font-martian)",
                }}
                tickLine={false}
                axisLine={false}
                allowDecimals={false}
              />
              {firstAhead && (
                <ReferenceLine
                  x={firstAhead}
                  stroke="var(--color-ink)"
                  strokeDasharray="3 4"
                  label={{
                    value: "window",
                    position: "insideTopRight",
                    fill: AXIS,
                    fontSize: 10,
                    fontFamily: "var(--font-martian)",
                  }}
                />
              )}
              <Tooltip
                cursor={{ fill: "var(--color-bone-sunk)" }}
                contentStyle={{
                  background: "var(--color-bone-raised)",
                  border: "1px solid var(--color-ink)",
                  borderRadius: 8,
                  boxShadow: "none",
                  fontSize: 12,
                  fontFamily: "var(--font-martian)",
                  color: "var(--color-ink)",
                }}
                labelStyle={{ color: "var(--color-ink-soft)" }}
                formatter={(value: number, _n, item) => [
                  `${value} mm${item?.payload?.ahead ? " · in the window" : ""}`,
                  SOURCE_TEXT[(item?.payload?.source as RainSource) ?? "typical"],
                ]}
              />
              <Bar dataKey="mm" radius={[2, 2, 0, 0]} maxBarSize={34} isAnimationActive={false}>
                {rows.map((row) => (
                  <Cell
                    key={row.day}
                    fill={
                      row.ahead
                        ? "var(--color-river-wash)"
                        : row.mm >= peak && peak > 0
                          ? "var(--color-river-deep)"
                          : "var(--color-river)"
                    }
                    stroke={row.ahead ? "var(--color-river-deep)" : "none"}
                    strokeDasharray={row.ahead ? "2 2" : undefined}
                  />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Text equivalent. The chart is never the only route to the number. */}
      <p className="sr-only">
        Daily rainfall for {districtName}:{" "}
        {rows
          .map(
            (r) =>
              `${r.label}, ${r.mm} millimetres, ${SOURCE_TEXT[r.source]}${r.ahead ? ", in the window" : ""}`,
          )
          .join("; ")}
        .
      </p>
    </section>
  );
}
