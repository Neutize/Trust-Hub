import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  output: "standalone",
  reactStrictMode: true,
  // No page uses next/image. This closes its public resize endpoint
  images: { unoptimized: true },
};

export default nextConfig;
