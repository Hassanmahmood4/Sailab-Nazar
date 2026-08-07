import { FloodIntro } from "@/components/hero/flood-intro";
import { GaugeHero } from "@/components/hero/gauge-hero";
import { FloodRecord } from "@/components/landing/flood-record";
import { HowItWorks } from "@/components/landing/how-it-works";
import { ExplainedAnswer } from "@/components/landing/explained-answer";
import { CoverageMap } from "@/components/landing/coverage-map";
import { SiteFooter } from "@/components/chrome/site-footer";

/* Present tense, then the record, then the method, then what the method
   actually hands you: an explained level, placed on a map. The closing
   call to action lives in the footer scene — see
   components/chrome/site-footer.tsx — rather than in its own band. */
export default function HomePage() {
  return (
    <>
      <FloodIntro />
      <GaugeHero />
      <FloodRecord />
      <HowItWorks />
      <ExplainedAnswer />
      <CoverageMap />
      <SiteFooter />
    </>
  );
}
