"use client";

import type { SeasonRecord } from "@/lib/history";

/**
 * The observed record, sitting under the forecast and labelled as a
 * different kind of claim. The forecast above it is simulated hydrology;
 * every number here is measured — NASA POWER rainfall since 1981, NDMA and
 * PDNA damage reporting since 2010 — so the panel says which years, how
 * much rain, and where the figures came from.
 */

function pct(value: number) {
  return value < 0.15 ? "<0.1%" : `${value.toFixed(1)}%`;
}

export function SeasonRecordPanel({ record }: { record: SeasonRecord }) {
  const { floods, seasonsOnRecord } = record;

  return (
    <section className="rounded-[12px] border border-rule bg-bone-raised px-5 py-4">
      <div className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
        <h3 className="text-[0.9375rem] font-bold tracking-tight">
          The observed record
        </h3>
        <p className="mark">2010–{2010 + seasonsOnRecord - 1} · real data</p>
      </div>

      <p className="mt-3 max-w-[68ch] text-[0.875rem] leading-relaxed text-ink-soft">
        {floods.length === 0 ? (
          <>
            {record.district} does not appear in the national flood damage
            record for these {seasonsOnRecord} monsoon seasons. That means no
            reported major event, not no flooding.
          </>
        ) : (
          <>
            {record.district} recorded a major flood in{" "}
            <span className="font-semibold text-ink">
              {floods.length} of {seasonsOnRecord}
            </span>{" "}
            monsoon seasons:{" "}
            {floods.map((f, i) => (
              <span key={f.year}>
                {i > 0 && ", "}
                <span className="readout text-ink">{f.year}</span> (
                {f.event.replace(/^\d{4}\s/, "")},{" "}
                {f.peopleAffected.toLocaleString("en-GB")} affected)
              </span>
            ))}
            .
          </>
        )}
      </p>

      <dl className="mt-4 grid gap-3 sm:grid-cols-2">
        <div className="rounded-[8px] border border-rule bg-bone-sunk px-4 py-3">
          <dt className="text-[0.8125rem] text-ink-soft">
            A median monsoon here ({Math.round(record.typicalMonsoonMm)} mm)
          </dt>
          <dd className="readout mt-1 text-[1.375rem] font-semibold text-ink">
            {pct(record.typicalSeasonPct)}
          </dd>
        </div>
        <div className="rounded-[8px] border border-rule bg-bone-sunk px-4 py-3">
          <dt className="text-[0.8125rem] text-ink-soft">
            Its wettest on record — {record.wettestYear} (
            {Math.round(record.wettestMonsoonMm)} mm,{" "}
            {Math.round(record.wettestMax3dMm)} mm in three days)
          </dt>
          <dd className="readout mt-1 text-[1.375rem] font-semibold text-ink">
            {pct(record.wettestSeasonPct)}
          </dd>
        </div>
      </dl>

      <p className="mt-3 max-w-[68ch] text-[0.8125rem] leading-relaxed text-ink-soft">
        Modelled chance of a <em>reportable</em> flood across a whole monsoon —
        a different question from the forecast above, which covers the next few
        days. Fitted on {record.rows.toLocaleString("en-GB")} district-seasons
        carrying {record.positives} recorded events: {record.basis}. Rainfall is
        measured at this district's own coordinates and read against its
        1981–2009 normal. Floods too small to reach a damage report sit in the
        negative class, so treat these as a floor.
      </p>
    </section>
  );
}
