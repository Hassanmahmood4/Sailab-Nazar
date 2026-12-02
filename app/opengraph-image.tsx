import { ImageResponse } from "next/og";

export const alt = "Sailab Nazar — flood risk by district, Pakistan";
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";

/**
 * Link preview, built from the same palette as the site: bone ground, the
 * river depth ramp stacked as flat planes, and a painted staff gauge
 * standing in the water. Generated at build time — no runtime cost.
 */
export default function OpengraphImage() {
  return new ImageResponse(
    (
      <div
        style={{
          width: "100%",
          height: "100%",
          display: "flex",
          flexDirection: "column",
          justifyContent: "space-between",
          background: "#EEF4F8",
          position: "relative",
          fontFamily: "sans-serif",
        }}
      >
        <div style={{ display: "flex", flexDirection: "column", padding: "72px 72px 0" }}>
          <div style={{ display: "flex", fontSize: 26, letterSpacing: 2, color: "#526375" }}>
            flood risk forecasting · pakistan
          </div>
          <div
            style={{
              display: "flex",
              marginTop: 28,
              fontSize: 104,
              fontWeight: 800,
              letterSpacing: -3,
              color: "#131F2D",
            }}
          >
            Sailab Nazar
          </div>
          <div
            style={{
              display: "flex",
              marginTop: 20,
              maxWidth: 760,
              fontSize: 32,
              lineHeight: 1.35,
              color: "#526375",
            }}
          >
            Satellite flood maps, rainfall and disaster records turned
            into a plain-language flood risk for any district.
          </div>
        </div>

        {/* Water: three flat planes of the depth ramp. */}
        <div style={{ display: "flex", flexDirection: "column", width: "100%" }}>
          <div style={{ display: "flex", height: 54, background: "#85C3EE" }} />
          <div style={{ display: "flex", height: 74, background: "#4B9AD6" }} />
          <div style={{ display: "flex", height: 96, background: "#14426D" }} />
        </div>

        {/* Painted staff gauge standing in the channel. */}
        <div
          style={{
            position: "absolute",
            right: 108,
            bottom: 0,
            display: "flex",
            height: 300,
            alignItems: "flex-start",
          }}
        >
          <div style={{ display: "flex", width: 16, height: 300, background: "#F7FBFD" }} />
          <div
            style={{
              display: "flex",
              flexDirection: "column",
              justifyContent: "space-between",
              height: 300,
              paddingTop: 18,
              paddingBottom: 18,
            }}
          >
            {[36, 22, 36, 22, 36, 22].map((w, i) => (
              <div key={i} style={{ display: "flex", width: w, height: 5, background: "#F7FBFD" }} />
            ))}
          </div>
        </div>
      </div>
    ),
    size,
  );
}
