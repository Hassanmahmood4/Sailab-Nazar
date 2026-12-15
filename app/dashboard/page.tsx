import type { Metadata } from "next";
import { DashboardShell } from "@/components/dashboard/dashboard-shell";

export const metadata: Metadata = {
  title: "Flood risk by district",
  description:
    "Pick a district, a date and a window to get the chance of flooding, the reasons behind it, typical rainfall and the district's flood record.",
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
            Every answer comes with the reasons that produced it. Nothing here
            replaces an official warning.
          </p>
        </div>
      </div>
      <DashboardShell />
    </>
  );
}
