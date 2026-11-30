"use client";

import { useState, useEffect, useCallback, useRef } from "react";
import {
  BookOpen,
  Upload,
  Trash2,
  Search,
  Wrench,
  Mic,
  Volume2,
  CheckCircle2,
  AlertCircle,
  RefreshCw,
} from "lucide-react";

interface RagDocument {
  id: string;
  filename: string;
  content_type: string;
  char_count: number;
  chunk_count: number;
  parser_used: string;
  created_at: string | null;
}

interface RagMatch {
  chunk_id: string;
  document_id: string;
  filename: string;
  chunk_index: number;
  content: string;
  score: number;
  embedding_model: string;
}

interface McpTool {
  name: string;
  description?: string;
}

interface CapabilityStatus {
  rag?: {
    embeddings?: { available: boolean; fallback_active: boolean };
    parser?: { available: boolean; native_text_supported: boolean };
  };
  audio?: {
    stt?: { available: boolean };
    tts?: { available: boolean; default_voice?: string };
  };
  mcp?: {
    available: boolean;
    offline_mode?: boolean;
  };
}

function getCsrfToken(): string | null {
  if (typeof document === "undefined") return null;
  const match = document.cookie.match(/(?:^|;\s*)kultura_csrf=([^;]+)/);
  return match ? decodeURIComponent(match[1]) : null;
}

export function KnowledgeView() {
  const [docs, setDocs] = useState<RagDocument[]>([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [queryText, setQueryText] = useState("");
  const [matches, setMatches] = useState<RagMatch[]>([]);
  const [querying, setQuerying] = useState(false);
  const [mcpTools, setMcpTools] = useState<McpTool[]>([]);
  const [status, setStatus] = useState<CapabilityStatus>({});
  const fileRef = useRef<HTMLInputElement>(null);

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [docsRes, ragStRes, audioStRes, mcpStRes, mcpToolsRes] = await Promise.all([
        fetch("/api/rag/documents", { credentials: "include" }),
        fetch("/api/rag/status", { credentials: "include" }),
        fetch("/api/audio/status", { credentials: "include" }),
        fetch("/api/mcp/status", { credentials: "include" }),
        fetch("/api/mcp/tools", { credentials: "include" }),
      ]);

      if (docsRes.ok) {
        const d = await docsRes.json();
        setDocs(d.documents || []);
      }
      const nextStatus: CapabilityStatus = {};
      if (ragStRes.ok) nextStatus.rag = await ragStRes.json();
      if (audioStRes.ok) nextStatus.audio = await audioStRes.json();
      if (mcpStRes.ok) nextStatus.mcp = await mcpStRes.json();
      setStatus(nextStatus);

      if (mcpToolsRes.ok) {
        const t = await mcpToolsRes.json();
        setMcpTools(t.tools || []);
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load capabilities");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const handleUpload = async (file: File) => {
    setUploading(true);
    setError(null);
    try {
      const formData = new FormData();
      formData.append("file", file);
      const headers: Record<string, string> = {};
      const csrf = getCsrfToken();
      if (csrf) headers["X-CSRF-Token"] = csrf;

      const res = await fetch("/api/rag/documents", {
        method: "POST",
        credentials: "include",
        headers,
        body: formData,
      });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.detail || `Upload failed (${res.status})`);
      }
      await loadAll();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Upload failed");
    } finally {
      setUploading(false);
    }
  };

  const handleDelete = async (docId: string) => {
    setError(null);
    try {
      const headers: Record<string, string> = {};
      const csrf = getCsrfToken();
      if (csrf) headers["X-CSRF-Token"] = csrf;

      const res = await fetch(`/api/rag/documents/${docId}`, {
        method: "DELETE",
        credentials: "include",
        headers,
      });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.detail || "Delete failed");
      }
      setDocs((prev) => prev.filter((d) => d.id !== docId));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Delete failed");
    }
  };

  const handleQuery = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!queryText.trim()) return;
    setQuerying(true);
    setError(null);
    try {
      const headers: Record<string, string> = { "Content-Type": "application/json" };
      const csrf = getCsrfToken();
      if (csrf) headers["X-CSRF-Token"] = csrf;

      const res = await fetch("/api/rag/query", {
        method: "POST",
        credentials: "include",
        headers,
        body: JSON.stringify({ query: queryText.trim(), top_k: 4 }),
      });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.detail || "Query failed");
      }
      const data = await res.json();
      setMatches(data.matches || []);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Query failed");
    } finally {
      setQuerying(false);
    }
  };

  return (
    <div className="flex-1 h-full overflow-y-auto px-6 py-6 bg-[#131315] text-zinc-100">
      <div className="max-w-5xl mx-auto space-y-6">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-xl font-semibold flex items-center gap-2">
              <BookOpen className="w-5 h-5 text-pink-400" />
              Knowledge Base (RAG), Voice &amp; MCP Tools
            </h1>
            <p className="text-xs text-zinc-400 mt-1">
              Private per-user document indexing, Whisper STT / Kokoro TTS voice sidecars, and Model Context Protocol tools.
            </p>
          </div>
          <button
            onClick={loadAll}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-zinc-800 hover:bg-zinc-700 text-xs text-zinc-200 transition"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? "animate-spin" : ""}`} />
            Refresh
          </button>
        </div>

        {error && (
          <div className="p-3 rounded-lg bg-red-500/10 border border-red-500/30 text-xs text-red-300 flex items-center gap-2">
            <AlertCircle className="w-4 h-4 flex-shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {/* Capability Sidecar Status Cards */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
          <div className="p-3.5 rounded-xl bg-zinc-900/70 border border-zinc-800">
            <div className="flex items-center justify-between text-xs text-zinc-400">
              <span className="flex items-center gap-1.5"><BookOpen className="w-3.5 h-3.5 text-pink-400" /> RAG Embeddings</span>
              {status.rag?.embeddings?.available ? (
                <CheckCircle2 className="w-4 h-4 text-emerald-400" />
              ) : (
                <span className="text-[10px] px-1.5 py-0.5 rounded bg-amber-500/15 text-amber-300">Fallback</span>
              )}
            </div>
            <div className="text-xs text-zinc-300 mt-2">
              {status.rag?.embeddings?.available ? "HF TEI Active" : "Local BoW-128 Active"}
            </div>
          </div>

          <div className="p-3.5 rounded-xl bg-zinc-900/70 border border-zinc-800">
            <div className="flex items-center justify-between text-xs text-zinc-400">
              <span className="flex items-center gap-1.5"><Mic className="w-3.5 h-3.5 text-sky-400" /> Whisper STT</span>
              {status.audio?.stt?.available ? (
                <CheckCircle2 className="w-4 h-4 text-emerald-400" />
              ) : (
                <span className="text-[10px] px-1.5 py-0.5 rounded bg-zinc-800 text-zinc-400">Standby</span>
              )}
            </div>
            <div className="text-xs text-zinc-300 mt-2">
              {status.audio?.stt?.available ? "Ready (:9000)" : "Start --profile voice"}
            </div>
          </div>

          <div className="p-3.5 rounded-xl bg-zinc-900/70 border border-zinc-800">
            <div className="flex items-center justify-between text-xs text-zinc-400">
              <span className="flex items-center gap-1.5"><Volume2 className="w-3.5 h-3.5 text-purple-400" /> Kokoro TTS</span>
              {status.audio?.tts?.available ? (
                <CheckCircle2 className="w-4 h-4 text-emerald-400" />
              ) : (
                <span className="text-[10px] px-1.5 py-0.5 rounded bg-zinc-800 text-zinc-400">Standby</span>
              )}
            </div>
            <div className="text-xs text-zinc-300 mt-2">
              {status.audio?.tts?.available ? "Ready (:8880)" : "Start --profile voice"}
            </div>
          </div>

          <div className="p-3.5 rounded-xl bg-zinc-900/70 border border-zinc-800">
            <div className="flex items-center justify-between text-xs text-zinc-400">
              <span className="flex items-center gap-1.5"><Wrench className="w-3.5 h-3.5 text-amber-400" /> MCP Gateway</span>
              {status.mcp?.available ? (
                <CheckCircle2 className="w-4 h-4 text-emerald-400" />
              ) : (
                <span className="text-[10px] px-1.5 py-0.5 rounded bg-zinc-800 text-zinc-400">Standby</span>
              )}
            </div>
            <div className="text-xs text-zinc-300 mt-2">
              {status.mcp?.available ? `${mcpTools.length} tools loaded` : "Start --profile mcp"}
            </div>
          </div>
        </div>

        {/* Document Upload & List */}
        <div className="p-5 rounded-2xl bg-zinc-900/60 border border-zinc-800 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold">Your Private Documents ({docs.length})</h2>
            <div>
              <input
                ref={fileRef}
                type="file"
                accept=".txt,.md,.markdown,.csv,.json,.pdf,.docx,.py,.ts,.js"
                className="hidden"
                onChange={(e) => {
                  const f = e.target.files?.[0];
                  if (f) handleUpload(f);
                  e.target.value = "";
                }}
              />
              <button
                onClick={() => fileRef.current?.click()}
                disabled={uploading}
                className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-pink-600 hover:bg-pink-500 text-xs font-medium text-white transition disabled:opacity-50"
              >
                <Upload className="w-3.5 h-3.5" />
                {uploading ? "Indexing..." : "Upload Document"}
              </button>
            </div>
          </div>

          {docs.length === 0 ? (
            <div className="text-xs text-zinc-500 py-6 text-center border border-dashed border-zinc-800 rounded-xl">
              No documents indexed yet. Upload `.txt`, `.md`, `.json`, `.csv`, or `.pdf`/`.docx` (with Docling) to search privately.
            </div>
          ) : (
            <div className="divide-y divide-zinc-800/80">
              {docs.map((doc) => (
                <div key={doc.id} className="py-2.5 flex items-center justify-between text-xs">
                  <div>
                    <div className="font-medium text-zinc-200">{doc.filename}</div>
                    <div className="text-zinc-500 text-[11px]">
                      {doc.chunk_count} chunks · {doc.char_count.toLocaleString()} chars · parser: {doc.parser_used}
                    </div>
                  </div>
                  <button
                    onClick={() => handleDelete(doc.id)}
                    className="p-1.5 rounded-lg text-zinc-500 hover:text-red-400 hover:bg-red-500/10 transition"
                    title="Delete document"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Semantic Search Test */}
        <div className="p-5 rounded-2xl bg-zinc-900/60 border border-zinc-800 space-y-4">
          <h2 className="text-sm font-semibold">Semantic Retrieval Playground</h2>
          <form onSubmit={handleQuery} className="flex gap-2">
            <input
              type="text"
              value={queryText}
              onChange={(e) => setQueryText(e.target.value)}
              placeholder="Ask a question across your indexed documents..."
              className="flex-1 px-3 py-2 rounded-lg bg-zinc-950 border border-zinc-800 text-xs text-zinc-100 focus:outline-none focus:border-pink-500"
            />
            <button
              type="submit"
              disabled={querying || !queryText.trim()}
              className="flex items-center gap-1.5 px-4 py-2 rounded-lg bg-zinc-800 hover:bg-zinc-700 text-xs font-medium text-zinc-100 disabled:opacity-50"
            >
              <Search className="w-3.5 h-3.5" />
              {querying ? "Searching..." : "Search"}
            </button>
          </form>

          {matches.length > 0 && (
            <div className="space-y-2.5">
              {matches.map((m) => (
                <div key={m.chunk_id} className="p-3 rounded-xl bg-zinc-950/80 border border-zinc-800 text-xs space-y-1">
                  <div className="flex items-center justify-between text-[11px] text-zinc-400">
                    <span className="font-medium text-pink-400">{m.filename} (chunk #{m.chunk_index})</span>
                    <span>score: {m.score} · {m.embedding_model}</span>
                  </div>
                  <p className="text-zinc-300 leading-relaxed">{m.content}</p>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* MCP Tools List */}
        {mcpTools.length > 0 && (
          <div className="p-5 rounded-2xl bg-zinc-900/60 border border-zinc-800 space-y-3">
            <h2 className="text-sm font-semibold flex items-center gap-2">
              <Wrench className="w-4 h-4 text-amber-400" />
              Available MCP Tools ({mcpTools.length})
            </h2>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
              {mcpTools.map((tool) => (
                <div key={tool.name} className="p-2.5 rounded-lg bg-zinc-950 border border-zinc-800 text-xs">
                  <div className="font-mono text-amber-300">{tool.name}</div>
                  {tool.description && <div className="text-zinc-500 text-[11px] mt-0.5">{tool.description}</div>}
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
