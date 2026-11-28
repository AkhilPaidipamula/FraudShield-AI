const backend = process.env.FRAUDSHIELD_API || "http://127.0.0.1:8000";
export default {
  devIndicators: false,
  experimental: { cpus: 2 },
  async rewrites() {
    return [
      { source: "/api/:path*", destination: backend + "/api/:path*" },
      { source: "/figures/:path*", destination: backend + "/figures/:path*" },
    ];
  },
};
