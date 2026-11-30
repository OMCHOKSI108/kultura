import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Kultura — Private Self-Hosted AI Gateway with Real GPU Energy & Cost Metering",
  description:
    "Run a secure, private AI inference gateway on your GPU machine in one command. Multi-provider VRAM orchestration, 10 Hz NVML Joule metering, Voice STT/TTS, RAG, MCP & strict RBAC.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className="dark scroll-smooth">
      <body className="antialiased selection:bg-pink-500/30 selection:text-pink-200">{children}</body>
    </html>
  );
}
