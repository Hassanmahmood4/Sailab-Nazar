/**
 * The record. A ruled ledger of the last three major flood years, not a
 * stat-card grid. 2022 gets the emphasis band because it is the reference
 * event everything downstream is calibrated against.
 */

type Entry = {
  year: string;
  headline: string;
  figures: { value: string; unit: string; label: string }[];
  note: string;
  emphasis?: boolean;
  provisional?: boolean;
};
