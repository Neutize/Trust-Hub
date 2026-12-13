import { ImageResponse } from "next/og";
import { SITE_NAME } from "@/lib/site";

export const alt = `${SITE_NAME}: control what AI agents can see and do`;
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";

export default function Image() {
  return new ImageResponse(
    (
      <div style={{ width: "100%", height: "100%", display: "flex", flexDirection: "column", justifyContent: "space-between", padding: 80, background: "#56122a", color: "#fff" }}>
        <div style={{ fontSize: 36 }}>{SITE_NAME}</div>
        <div style={{ fontSize: 88, lineHeight: 1.05, maxWidth: 980 }}>Control what AI agents can see and do</div>
        <div style={{ fontSize: 32, color: "#ecd3da" }}>Identity, data protection, policy and a tamper-evident record</div>
      </div>
    ),
    size
  );
}
