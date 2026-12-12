import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  reactStrictMode: true,
  // Server-only packages stay out of client bundles.
  serverExternalPackages: ["@anthropic-ai/sdk"],
};

export default nextConfig;
