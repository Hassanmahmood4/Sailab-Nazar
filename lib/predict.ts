import { findDistrict, type ProvinceId } from "./geography";
import {
  levelFor,
  type Factor,
  type Prediction,
  type PredictionInput,
} from "./risk";

/**
 * Talks to the FastAPI service when NEXT_PUBLIC_API_URL is set, and falls
 * back to a deterministic local model otherwise, so the interface is fully
 * exercisable before the backend exists. Swapping to real predictions is
 * one environment variable.
 */

const API = process.env.NEXT_PUBLIC_API_URL;

export class PredictionError extends Error {
  constructor(
    message: string,
    readonly hint: string,
  ) {
    super(message);
    this.name = "PredictionError";
  }
}
