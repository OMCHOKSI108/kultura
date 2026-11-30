"use client";

import { useState } from "react";
import {
  Zap,
  ShieldCheck,
  Cpu,
  Mic,
  BookOpen,
  Wrench,
  Copy,
  Check,
  Terminal,
  ArrowRight,
  Lock,
  Activity,
} from "lucide-react";

const DEPLOY_COMMANDS = {
  compose: `curl -sSL https://raw.githubusercontent.com/OMCHOKSI108/kultura/main/docker-compose.yml -o docker-compose.yml
docker compose --profile all up -d`,
  standalone: `docker run -d --name kultura --gpus all \\
  -p 3000:3000 -p 8000:8000 -v kultura_models:/models \\
  omchoksi/kultura:latest`,
};

const FEATURES = [
  {
    icon: Cpu,
    color: "text-pink-400",
    bg: "bg-pink-500/10 border-pink-500/20",
    title: "5 Engines, Zero-Waste VRAM",
    desc: "Switch seamlessly between Ollama, llama.cpp, KoboldCpp, LM Studio, and Jan. Mutual-exclusion orchestration evicts idle models so 4 GB–16 GB GPUs never OOM.",
  },
  {
    icon: Zap,
    color: "text-amber-400",
    bg: "bg-amber-500/10 border-amber-500/20",
    title: "10 Hz Hardware Joule Meter",
    desc: "Samples real NVIDIA GPU wattage via NVML, subtracts calibrated idle baseline, and attributes active electricity cost per user and per API key—tagged MEASURED or ESTIMATED.",
  },
  {
    icon: Mic,
    color: "text-sky-400",
    bg: "bg-sky-500/10 border-sky-500/20",
    title: "Built-In Voice (STT & TTS)",
    desc: "Dictate prompts with Whisper Speech-to-Text and hear replies read aloud via Kokoro TTS, exposed through both the Web UI and OpenAI-compatible /v1/audio/* endpoints.",
  },
  {
    icon: BookOpen,
    color: "text-emerald-400",
    bg: "bg-emerald-500/10 border-emerald-500/20",
    title: "Private Per-User RAG",
    desc: "Index PDFs, DOCX, Markdown, and code via Docling + HF TEI Embeddings into PostgreSQL pgvector. Every document and chunk is strictly isolated by user RBAC.",
  },
  {
    icon: Wrench,
    color: "text-purple-400",
    bg: "bg-purple-500/10 border-purple-500/20",
    title: "MCP Tool Gateway",
    desc: "Connect standardized Model Context Protocol tools for filesystem, search, and databases—with automatic outbound tool blocking when KULTURA_OFFLINE=true.",
  },
  {
    icon: ShieldCheck,
    color: "text-rose-400",
    bg: "bg-rose-500/10 border-rose-500/20",
    title: "Enterprise RBAC & Caddy TLS",
    desc: "HttpOnly JWT sessions, double-submit CSRF tokens, non-root containers, restricted Docker socket proxy, and one-command Caddy 2 HTTPS deployment.",
  },
];

export default function MarketingPage() {
  const [mode, setMode] = useState<"compose" | "standalone">("compose");
  const [copied, setCopied] = useState(false);

  const handleCopy = () => {
    navigator.clipboard.writeText(DEPLOY_COMMANDS[mode]).then(() => {
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    });
  };

  return (
    <div className="min-h-screen bg-[#09090B] text-zinc-100">
      {/* Top Navbar */}
      <header className="sticky top-0 z-50 border-b border-zinc-800/80 bg-[#09090B]/85 backdrop-blur-md">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-3.5">
          <a href="#" className="flex items-center gap-3">
            <img src="/images/Kultura.png" alt="Kultura Logo" className="h-8 w-auto object-contain" />
            <span className="rounded-full border border-pink-500/30 bg-pink-500/10 px-2.5 py-0.5 text-[11px] font-medium text-pink-300">
              Self-Hosted AI Gateway
            </span>
          </a>
          <nav className="hidden md:flex items-center gap-7 text-sm text-zinc-400">
            <a href="#features" className="hover:text-white transition">Capabilities</a>
            <a href="#preview" className="hover:text-white transition">Workspace</a>
            <a href="#architecture" className="hover:text-white transition">Architecture</a>
            <a href="#deploy" className="hover:text-white transition">Deploy</a>
          </nav>
          <div className="flex items-center gap-3">
            <a
              href="https://github.com/OMCHOKSI108/kultura"
              target="_blank"
              rel="noreferrer"
              className="rounded-lg border border-zinc-700 bg-zinc-900 px-3.5 py-1.5 text-xs font-medium text-zinc-200 hover:bg-zinc-800 transition"
            >
              GitHub
            </a>
            <a
              href="#deploy"
              className="rounded-lg bg-pink-600 px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-pink-500 transition shadow-lg shadow-pink-950/50"
            >
              Get Started
            </a>
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <section className="relative overflow-hidden border-b border-zinc-800/60 pt-20 pb-24">
        <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(ellipse_at_top,_var(--tw-gradient-stops))] from-pink-900/20 via-transparent to-transparent" />
        <div className="relative mx-auto max-w-5xl px-6 text-center">
          <div className="inline-flex items-center gap-2 rounded-full border border-zinc-800 bg-zinc-900/80 px-4 py-1.5 text-xs text-zinc-300 mb-6">
            <Activity className="w-3.5 h-3.5 text-emerald-400" />
            <span>OpenAI-Compatible <code className="text-pink-300">/v1</code> · 5 Local Engines · Real NVML Wattage Metering</span>
          </div>

          <h1 className="text-4xl sm:text-6xl font-bold tracking-tight text-white leading-[1.1]">
            Your Private AI Gateway.
            <span className="block bg-gradient-to-r from-pink-400 via-rose-400 to-amber-300 bg-clip-text text-transparent mt-1">
              Measured Down to the Joule.
            </span>
          </h1>

          <p className="mx-auto mt-6 max-w-2xl text-base sm:text-lg text-zinc-400 leading-relaxed">
            Run one command on your GPU machine to give your entire team a private Chat UI, Cursor/Claude Code API keys,
            Whisper Voice, Private RAG, MCP Tools, and real hardware electricity cost per user.
          </p>

          {/* Interactive One-Command Deploy Box */}
          <div id="deploy" className="mx-auto mt-10 max-w-2xl rounded-2xl border border-zinc-800 bg-zinc-950/90 p-4 text-left shadow-2xl">
            <div className="flex items-center justify-between border-b border-zinc-800/80 pb-3 mb-3">
              <div className="flex items-center gap-2">
                <Terminal className="w-4 h-4 text-pink-400" />
                <button
                  onClick={() => setMode("compose")}
                  className={`px-2.5 py-1 rounded-md text-xs font-medium transition ${
                    mode === "compose" ? "bg-zinc-800 text-white" : "text-zinc-500 hover:text-zinc-300"
                  }`}
                >
                  Docker Compose (Full Stack)
                </button>
                <button
                  onClick={() => setMode("standalone")}
                  className={`px-2.5 py-1 rounded-md text-xs font-medium transition ${
                    mode === "standalone" ? "bg-zinc-800 text-white" : "text-zinc-500 hover:text-zinc-300"
                  }`}
                >
                  Single Container
                </button>
              </div>
              <button
                onClick={handleCopy}
                className="flex items-center gap-1.5 rounded-md border border-zinc-800 bg-zinc-900 px-2.5 py-1 text-xs text-zinc-300 hover:bg-zinc-800 transition"
              >
                {copied ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
                {copied ? "Copied" : "Copy"}
              </button>
            </div>
            <pre className="overflow-x-auto text-xs sm:text-sm font-mono text-emerald-300 leading-relaxed">
              <code>{DEPLOY_COMMANDS[mode]}</code>
            </pre>
          </div>

          <div className="mt-6 flex flex-wrap items-center justify-center gap-4 text-xs text-zinc-500">
            <span className="flex items-center gap-1.5"><Lock className="w-3.5 h-3.5 text-emerald-400" /> Air-gap ready (KULTURA_OFFLINE=true)</span>
            <span>·</span>
            <span>No model weights baked into images</span>
            <span>·</span>
            <span>Non-root hardened containers</span>
          </div>
        </div>
      </section>

      {/* Product Screenshot Showcase */}
      <section id="preview" className="py-20 border-b border-zinc-800/60 bg-zinc-950/40">
        <div className="mx-auto max-w-6xl px-6">
          <div className="text-center mb-12">
            <h2 className="text-3xl font-bold text-white">Built for Teams, Engineers &amp; Privacy</h2>
            <p className="mt-3 text-sm sm:text-base text-zinc-400 max-w-2xl mx-auto">
              Every reply surfaces real-time tokens/sec, TTFT, collapsible reasoning traces, and verified hardware energy cost.
            </p>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
            <div className="rounded-2xl border border-zinc-800 bg-zinc-900/50 p-3 shadow-xl">
              <img
                src="/images/chatarea.png"
                alt="Kultura Chat Workspace with Reasoning & Energy Telemetry"
                className="w-full rounded-xl border border-zinc-800/80 object-cover"
              />
              <div className="px-2 pt-3 pb-1 flex items-center justify-between text-xs text-zinc-400">
                <span className="font-medium text-zinc-200">Streaming Chat + Thinking Traces + Energy Chip</span>
                <span className="text-amber-300 font-mono">⚡ J · $ · tok/s · MEASURED</span>
              </div>
            </div>

            <div className="rounded-2xl border border-zinc-800 bg-zinc-900/50 p-3 shadow-xl">
              <img
                src="/images/newchatarea.png"
                alt="Kultura Multi-Provider Model Selector & Workspace"
                className="w-full rounded-xl border border-zinc-800/80 object-cover"
              />
              <div className="px-2 pt-3 pb-1 flex items-center justify-between text-xs text-zinc-400">
                <span className="font-medium text-zinc-200">Zero-Waste VRAM Mutual-Exclusion Switching</span>
                <span className="text-pink-300 font-mono">5 Engines · 1 Active GPU Slot</span>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Features Grid */}
      <section id="features" className="py-20 border-b border-zinc-800/60">
        <div className="mx-auto max-w-6xl px-6">
          <div className="text-center mb-14">
            <h2 className="text-3xl font-bold text-white">Complete Self-Hosted AI Capabilities</h2>
            <p className="mt-3 text-sm sm:text-base text-zinc-400">
              Everything your organization needs in one cohesive, RBAC-protected stack.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {FEATURES.map((f) => {
              const Icon = f.icon;
              return (
                <div
                  key={f.title}
                  className="rounded-2xl border border-zinc-800 bg-zinc-900/40 p-6 hover:border-zinc-700 transition"
                >
                  <div className={`inline-flex p-2.5 rounded-xl border ${f.bg} mb-4`}>
                    <Icon className={`w-5 h-5 ${f.color}`} />
                  </div>
                  <h3 className="text-base font-semibold text-white mb-2">{f.title}</h3>
                  <p className="text-sm text-zinc-400 leading-relaxed">{f.desc}</p>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* Architecture Diagram */}
      <section id="architecture" className="py-20 border-b border-zinc-800/60 bg-zinc-950/40">
        <div className="mx-auto max-w-5xl px-6 text-center">
          <h2 className="text-3xl font-bold text-white mb-3">Hardened Microservice Architecture</h2>
          <p className="text-sm sm:text-base text-zinc-400 mb-10 max-w-2xl mx-auto">
            Isolated PostgreSQL 16 + pgvector persistence, restricted Docker socket proxy, and optional Caddy automatic TLS.
          </p>
          <div className="rounded-2xl border border-zinc-800 bg-zinc-900/50 p-4 shadow-2xl">
            <img
              src="/images/architecture.png"
              alt="Kultura System Architecture"
              className="w-full rounded-xl"
            />
          </div>
        </div>
      </section>

      {/* Bottom CTA & Footer */}
      <footer className="py-16 text-center">
        <div className="mx-auto max-w-3xl px-6">
          <img src="/images/Kultura.png" alt="Kultura Logo" className="mx-auto h-10 w-auto mb-5" />
          <h2 className="text-2xl font-bold text-white">Ready to run private AI on your own GPU?</h2>
          <p className="mt-2 text-sm text-zinc-400">
            Deploy in 60 seconds with Docker Compose or pull <code className="text-pink-300">omchoksi/kultura:latest</code>.
          </p>
          <div className="mt-6 flex flex-wrap justify-center gap-4">
            <a
              href="https://github.com/OMCHOKSI108/kultura"
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-2 rounded-xl bg-pink-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-pink-500 transition"
            >
              View on GitHub <ArrowRight className="w-4 h-4" />
            </a>
            <a
              href="https://hub.docker.com/r/omchoksi/kultura"
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-2 rounded-xl border border-zinc-700 bg-zinc-900 px-5 py-2.5 text-sm font-semibold text-zinc-200 hover:bg-zinc-800 transition"
            >
              Docker Hub
            </a>
          </div>
          <p className="mt-10 text-xs text-zinc-600">
            Kultura AI Inference Gateway · Apache-2.0 License
          </p>
        </div>
      </footer>
    </div>
  );
}
