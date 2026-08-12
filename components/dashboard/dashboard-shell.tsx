"use client";

import { useRef, useState } from "react";
import { RiskForm } from "./risk-form";
import {
  ResultEmpty,
  ResultError,
  ResultSkeleton,
  RiskResult,
} from "./risk-result";
import { findDistrict, type District, type ProvinceId } from "@/lib/geography";
import { predict, PredictionError } from "@/lib/predict";
import { fetchSeasonRecord, type SeasonRecord } from "@/lib/history";
import type { Prediction, PredictionInput } from "@/lib/risk";

type State =
  | { kind: "idle" }
  | { kind: "loading" }
  | { kind: "error"; message: string; hint: string }
  | {
      kind: "done";
      prediction: Prediction;
      district: District;
      horizon: string;
      seasonRecord: SeasonRecord | null;
    };

export function DashboardShell() {
  const [state, setState] = useState<State>({ kind: "idle" });
  const lastInput = useRef<PredictionInput | null>(null);
  const resultRef = useRef<HTMLDivElement>(null);

  async function run(values: PredictionInput) {
    lastInput.current = values;
    setState({ kind: "loading" });

    const district = findDistrict(values.province as ProvinceId, values.district);
    if (!district) {
      setState({
        kind: "error",
        message: `${values.district} is not in the coverage list.`,
        hint: "Pick the district again from the list.",
      });
      return;
    }

    try {
      // The forecast is the answer; the seasonal record is context beside
      // it. Fetched together, but a failure on the second one must never
      // take the first one down — fetchSeasonRecord resolves to null.
      const [prediction, seasonRecord] = await Promise.all([
        predict(values),
        fetchSeasonRecord(values.province, values.district),
      ]);
      setState({
        kind: "done",
        prediction,
        district,
        horizon: values.horizon,
        seasonRecord,
      });
      // On narrow screens the result sits below the fold after submit.
      if (window.matchMedia("(max-width: 1023px)").matches) {
        resultRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
      }
    } catch (err) {
      const e =
        err instanceof PredictionError
          ? err
          : new PredictionError(
              "Something went wrong on our side.",
              "Try again in a moment. Nothing you entered was lost.",
            );
      setState({ kind: "error", message: e.message, hint: e.hint });
    }
  }

  return (
    <div className="mx-auto grid max-w-[1400px] gap-x-10 gap-y-8 px-5 py-8 sm:px-8 lg:grid-cols-12 lg:py-12">
      <div className="lg:col-span-4 xl:col-span-3">
        <div className="lg:sticky lg:top-20">
          <RiskForm onSubmit={run} pending={state.kind === "loading"} />
        </div>
      </div>

      <div
        ref={resultRef}
        className="scroll-mt-20 lg:col-span-8 xl:col-span-9"
        aria-live="polite"
        aria-busy={state.kind === "loading"}
      >
        {state.kind === "idle" && <ResultEmpty />}
        {state.kind === "loading" && <ResultSkeleton />}
        {state.kind === "error" && (
          <ResultError
            message={state.message}
            hint={state.hint}
            onRetry={() => lastInput.current && run(lastInput.current)}
          />
        )}
        {state.kind === "done" && (
          <RiskResult
            prediction={state.prediction}
            district={state.district}
            horizon={state.horizon}
            seasonRecord={state.seasonRecord}
          />
        )}
      </div>
    </div>
  );
}
