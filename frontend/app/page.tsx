"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { Header } from "@/components/layout/Header";
import { AppModals } from "@/components/modals/AppModals";
import { ResultsView } from "@/components/results/ResultsView";
import { SearchCluster } from "@/components/search/SearchCluster";
import { copyText, download, toJson, toMarkdown, toTxt } from "@/lib/export";
import type { OsintModule, SearchMeta, User } from "@/lib/types";
import { API, applyAccent, authHeader } from "@/lib/utils";

export default function Home() {
  const [query, setQuery] = useState("");
  const [mode, setMode] = useState<"search" | "ai">("search");
  const [view, setView] = useState<"home" | "results">("home");
  const [modules, setModules] = useState<OsintModule[]>([]);
  const [meta, setMeta] = useState<SearchMeta | null>(null);
  const [recordCount, setRecordCount] = useState(0);
  const [running, setRunning] = useState(false);
  const [modal, setModal] = useState<"settings" | "messages" | "auth" | null>(null);
  const [user, setUser] = useState<User | null>(null);
  const sourceRef = useRef<EventSource | null>(null);

  useEffect(() => {
    applyAccent(localStorage.getItem("kaneki_accent") || "#36C879");
    const token = localStorage.getItem("kaneki_token");
    if (!token) return;
    fetch(`${API}/api/auth/me`, { headers: authHeader() })
      .then((r) => (r.ok ? r.json() : null))
      .then((u) => u && setUser(u))
      .catch(() => localStorage.removeItem("kaneki_token"));
  }, []);

  const stop = () => {
    sourceRef.current?.close();
    sourceRef.current = null;
  };

  const startSearch = useCallback(() => {
    const q = query.trim();
    if (!q) return;
    stop();
    setView("results");
    setModules([]);
    setRecordCount(0);
    setRunning(true);
    setMeta({
      query: q,
      original: q,
      query_type: "unknown",
      type_label: "target",
      mode,
    });

    const url = `${API}/api/search/stream?q=${encodeURIComponent(q)}&mode=${mode}`;
    const es = new EventSource(url);
    sourceRef.current = es;

    es.addEventListener("meta", (ev) => {
      setMeta(JSON.parse((ev as MessageEvent).data));
    });
    es.addEventListener("module", (ev) => {
      const item = JSON.parse((ev as MessageEvent).data) as OsintModule;
      setModules((prev) => {
        const i = prev.findIndex((m) => m.id === item.id);
        if (i === -1) return [...prev, item];
        const next = [...prev];
        next[i] = item;
        return next;
      });
    });
    es.addEventListener("progress", (ev) => {
      const p = JSON.parse((ev as MessageEvent).data);
      if (typeof p.record_count === "number") setRecordCount(p.record_count);
    });
    es.addEventListener("done", (ev) => {
      const p = JSON.parse((ev as MessageEvent).data);
      setRecordCount(p.record_count || 0);
      if (Array.isArray(p.modules)) setModules(p.modules);
      setRunning(false);
      es.close();
    });
    es.addEventListener("fail", (ev) => {
      const p = JSON.parse((ev as MessageEvent).data);
      setModules((prev) => [
        ...prev,
        { id: "fail", title: "Error", status: "error", count: 0, data: { error: p.message } },
      ]);
    });
    es.onerror = () => {
      es.close();
      setRunning(false);
    };
  }, [query, mode]);

  useEffect(() => () => stop(), []);

  function exportPayload() {
    if (!meta) return "";
    const fmt = localStorage.getItem("kaneki_export") || "json";
    if (fmt === "txt") return toTxt(meta, modules);
    if (fmt === "md") return toMarkdown(meta, modules);
    return toJson(meta, modules);
  }

  return (
    <div className="min-h-screen bg-bg">
      <Header
        authed={!!user}
        onHome={() => {
          stop();
          setRunning(false);
          setView("home");
          setQuery("");
          setModules([]);
          setRecordCount(0);
          setMeta(null);
        }}
        onSettings={() => setModal("settings")}
        onMessages={() => setModal("messages")}
        onAuth={() => setModal("auth")}
      />

      {view === "home" ? (
        <div className="flex min-h-[calc(100vh-88px)] items-center justify-center pb-24">
          <SearchCluster query={query} setQuery={setQuery} mode={mode} setMode={setMode} onSubmit={startSearch} />
        </div>
      ) : (
        <div className="pt-6">
          <div className="mb-8">
            <SearchCluster
              query={query}
              setQuery={setQuery}
              mode={mode}
              setMode={setMode}
              onSubmit={startSearch}
              compact
            />
          </div>
          {meta && (
            <ResultsView
              meta={meta}
              modules={modules}
              recordCount={recordCount}
              running={running}
              onClose={() => {
                stop();
                setRunning(false);
                setView("home");
                setModules([]);
              }}
              onCopy={async () => {
                const text = exportPayload();
                await copyText(text);
                if (meta) {
                  const fmt = localStorage.getItem("kaneki_export") || "json";
                  const body = fmt === "txt" ? toTxt(meta, modules) : fmt === "md" ? toMarkdown(meta, modules) : toJson(meta, modules);
                  download(`${meta.query}.${fmt === "md" ? "md" : fmt}`, body);
                }
              }}
              onNew={() => {
                stop();
                setRunning(false);
                setView("home");
                setQuery("");
                setModules([]);
                setRecordCount(0);
              }}
            />
          )}
        </div>
      )}

      <AppModals
        open={modal}
        onOpenChange={(v) => !v && setModal(null)}
        user={user}
        onAuthed={(token, u) => {
          localStorage.setItem("kaneki_token", token);
          setUser(u);
          setModal(null);
        }}
        onLogout={() => {
          localStorage.removeItem("kaneki_token");
          setUser(null);
          setModal(null);
        }}
      />
    </div>
  );
}
