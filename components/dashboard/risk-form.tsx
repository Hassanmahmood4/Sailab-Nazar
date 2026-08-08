"use client";

import { useEffect, useId } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import {
  PROVINCES,
  districtsIn,
  type ProvinceId,
} from "@/lib/geography";
import { HORIZONS, predictionInput, type PredictionInput } from "@/lib/risk";
