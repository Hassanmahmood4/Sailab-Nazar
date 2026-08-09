import type { Metadata } from "next";
import { DashboardShell } from "@/components/dashboard/dashboard-shell";

export const metadata: Metadata = {
  title: "Flood risk by district",
  description:
    "Pick a district and a horizon to get a flood risk level, the readings behind it, and the rainfall trend.",
};

export default function DashboardPage() {
  return (
    <>
      <div className="border-b border-rule px-5 py-6 sm:px-8">
        <div className="mx-auto max-w-[1400px]">
          <h1 className="display text-[clamp(1.75rem,3.4vw,2.5rem)] font-extrabold">
            Flood risk by district
          </h1>
          <p className="mt-2 max-w-[58ch] leading-relaxed text-ink-soft">
            Every forecast comes with the readings that produced it. Nothing here
            replaces an official warning.
          </p>
        </div>
      </div>
      <DashboardShell />
    </>
  );
}
