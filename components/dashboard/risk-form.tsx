"use client";

import { useEffect, useId, useRef } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import {
  PROVINCES,
  districtsIn,
  type ProvinceId,
} from "@/lib/geography";
import {
  HORIZONS,
  predictionInput,
  todayInPakistan,
  type PredictionInput,
} from "@/lib/risk";

function Chevron() {
  return (
    <svg
      width="12"
      height="12"
      viewBox="0 0 12 12"
      aria-hidden="true"
      className="pointer-events-none absolute top-1/2 right-3.5 -translate-y-1/2 text-ink-soft"
    >
      <path
        d="M2.5 4.5 6 8l3.5-3.5"
        fill="none"
        stroke="currentColor"
        strokeWidth="1.5"
        strokeLinecap="square"
      />
    </svg>
  );
}

const selectClass =
  "h-11 w-full appearance-none rounded-[8px] border border-rule bg-bone-raised px-3.5 pr-9 text-[0.9375rem] text-ink transition-colors duration-150 hover:border-rule-strong focus:border-ink focus:outline-none disabled:cursor-not-allowed disabled:bg-bone-sunk disabled:text-ink-soft";

export function RiskForm({
  onSubmit,
  pending,
}: {
  onSubmit: (values: PredictionInput) => void;
  pending: boolean;
}) {
  const uid = useId();
  const {
    register,
    handleSubmit,
    watch,
    setValue,
    formState: { errors, isSubmitted },
  } = useForm<PredictionInput>({
    resolver: zodResolver(predictionInput),
    defaultValues: {
      province: "",
      district: "",
      date: todayInPakistan(),
      horizon: "3d",
      heavyRainNow: false,
    },
  });

  const province = watch("province") as ProvinceId | "";
  const horizon = watch("horizon");
  const districts = districtsIn(province);

  // Province drives the district list; a stale district would submit a
  // pairing the model has never seen. Clear it only when the province
  // actually changes — not when the form's submitted state flips, which
  // used to wipe the district right after every submit.
  const lastProvince = useRef(province);
  useEffect(() => {
    if (lastProvince.current === province) return;
    lastProvince.current = province;
    setValue("district", "", { shouldValidate: isSubmitted });
  }, [province, setValue, isSubmitted]);

  return (
    <form
      onSubmit={handleSubmit(onSubmit)}
      noValidate
      className="border border-rule bg-bone-raised"
    >
      <div className="border-b border-rule px-5 py-4">
        <h2 className="text-[1.0625rem] font-bold tracking-tight">
          Check flood risk
        </h2>
        <p className="mark mt-1">district · date · horizon · conditions</p>
      </div>

      <div className="space-y-5 px-5 py-6">
        {/* Province */}
        <div>
          <label
            htmlFor={`${uid}-province`}
            className="mb-1.5 block text-[0.8125rem] font-semibold"
          >
            Province or territory
          </label>
          <div className="relative">
            <select
              id={`${uid}-province`}
              className={selectClass}
              aria-invalid={!!errors.province}
              aria-describedby={errors.province ? `${uid}-province-err` : undefined}
              {...register("province")}
            >
              <option value="">Select a province</option>
              {PROVINCES.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.label}
                </option>
              ))}
            </select>
            <Chevron />
          </div>
          {errors.province && (
            <p id={`${uid}-province-err`} className="mt-1.5 text-[0.8125rem] text-vermilion">
              {errors.province.message}
            </p>
          )}
        </div>

        {/* District */}
        <div>
          <label
            htmlFor={`${uid}-district`}
            className="mb-1.5 block text-[0.8125rem] font-semibold"
          >
            District
          </label>
          <div className="relative">
            <select
              id={`${uid}-district`}
              className={selectClass}
              disabled={!province}
              aria-invalid={!!errors.district}
              aria-describedby={
                errors.district ? `${uid}-district-err` : `${uid}-district-help`
              }
              {...register("district")}
            >
              <option value="">
                {province ? "Select a district" : "Pick a province first"}
              </option>
              {districts.map((d) => (
                <option key={d.name} value={d.name}>
                  {d.name}
                </option>
              ))}
            </select>
            <Chevron />
          </div>
          {errors.district ? (
            <p id={`${uid}-district-err`} className="mt-1.5 text-[0.8125rem] text-vermilion">
              {errors.district.message}
            </p>
          ) : (
            province && (
              <p id={`${uid}-district-help`} className="mark mt-1.5">
                {districts.length} districts covered
              </p>
            )
          )}
        </div>

        {/* Date: today by default; any day of the year works, because the
            model reads the season, not a live feed. */}
        <div>
          <label
            htmlFor={`${uid}-date`}
            className="mb-1.5 block text-[0.8125rem] font-semibold"
          >
            Date
          </label>
          <input
            id={`${uid}-date`}
            type="date"
            className={selectClass.replace("appearance-none ", "").replace(" pr-9", "")}
            aria-invalid={!!errors.date}
            aria-describedby={errors.date ? `${uid}-date-err` : `${uid}-date-help`}
            {...register("date")}
          />
          {errors.date ? (
            <p id={`${uid}-date-err`} className="mt-1.5 text-[0.8125rem] text-vermilion">
              {errors.date.message}
            </p>
          ) : (
            <p id={`${uid}-date-help`} className="mark mt-1.5">
              today by default · the window starts the day after
            </p>
          )}
        </div>

        {/* Horizon: segmented, because the three options are one axis. */}
        <fieldset>
          <legend className="mb-1.5 text-[0.8125rem] font-semibold">
            Time horizon
          </legend>
          <div className="grid grid-cols-3 overflow-hidden rounded-[8px] border border-rule">
            {HORIZONS.map((h, i) => (
              <label
                key={h.value}
                className={`relative cursor-pointer px-2 py-2.5 text-center text-[0.8125rem] transition-colors duration-150 ${
                  i > 0 ? "border-l border-rule" : ""
                } ${
                  horizon === h.value
                    ? "bg-ink font-semibold text-bone"
                    : "bg-bone-raised text-ink-soft hover:bg-bone-sunk hover:text-ink"
                }`}
              >
                <input
                  type="radio"
                  value={h.value}
                  className="sr-only"
                  {...register("horizon")}
                />
                {h.value === "24h" ? "24 hours" : h.value === "3d" ? "3 days" : "1 week"}
              </label>
            ))}
          </div>
          <p className="mark mt-1.5">
            {HORIZONS.find((h) => h.value === horizon)?.note}
          </p>
        </fieldset>

        {/* Local condition */}
        <label className="flex cursor-pointer items-start gap-3 rounded-[8px] border border-rule px-3.5 py-3 transition-colors duration-150 hover:border-rule-strong has-checked:border-ink has-checked:bg-river-wash">
          <input
            type="checkbox"
            className="mt-0.5 h-4 w-4 shrink-0 accent-[var(--color-river-deep)]"
            {...register("heavyRainNow")}
          />
          <span>
            <span className="block text-[0.875rem] font-medium">
              Heavy rain in your area right now
            </span>
            <span className="mark mt-0.5 block">
              20 mm or more of rain today, which raises the chance
            </span>
          </span>
        </label>
      </div>

      <div className="border-t border-rule px-5 py-4">
        <button
          type="submit"
          disabled={pending}
          className="h-11 w-full rounded-[8px] border border-ink bg-ink text-[0.9375rem] font-semibold text-bone transition-colors duration-150 ease-[var(--ease-out-quart)] hover:bg-river-deep active:bg-river-deep disabled:cursor-wait disabled:border-rule-strong disabled:bg-bone-sunk disabled:text-ink-soft"
        >
          {pending ? "Checking the records" : "Check flood risk"}
        </button>
      </div>
    </form>
  );
}
