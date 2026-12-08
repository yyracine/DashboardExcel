import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Next.js écrit sinon un AGENTS.md et des consignes de mise à jour dans le
  // dossier : ce projet gère ses propres documents.
  agentRules: false,
  experimental: { agentUpgrade: false },
};

export default nextConfig;
