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
