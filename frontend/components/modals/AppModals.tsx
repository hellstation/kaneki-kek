"use client";

import { useEffect, useState } from "react";
import { Dialog, DialogContent } from "@/components/ui/dialog";
import { API, applyAccent, authHeader } from "@/lib/utils";
import type { User } from "@/lib/types";

type Props = {
  open: "settings" | "messages" | "auth" | null;
  onOpenChange: (v: boolean) => void;
  user: User | NoneUser;
  onAuthed: (token: string, user: User) => void;
  onLogout: () => void;
};

type NoneUser = User | null;

export function AppModals({ open, onOpenChange, user, onAuthed, onLogout }: Props) {
  const shown = open !== null;
  return (
    <Dialog open={shown} onOpenChange={onOpenChange}>
      {open === "settings" && (
        <DialogContent title="Settings">
          <SettingsForm user={user} />
        </DialogContent>
      )}
      {open === "messages" && (
        <DialogContent title="Messages">
          <MessagesPanel user={user} />
        </DialogContent>
      )}
      {open === "auth" && (
        <DialogContent title={user ? "Account" : "Sign in"}>
          <AuthPanel user={user} onAuthed={onAuthed} onLogout={onLogout} />
        </DialogContent>
      )}
    </Dialog>
  );
}

const ACCENTS = ["green", "blue", "cyan", "purple", "pink", "white"] as const;

function swatchVar(id: string) {
  return `var(--swatch-${id})`;
}

function swatchHex(id: string) {
  return getComputedStyle(document.documentElement).getPropertyValue(`--swatch-${id}`).trim();
}

function SettingsForm({ user }: { user: User | null }) {
  const [exportFormat, setExportFormat] = useState("json");
  const [autoExpand, setAutoExpand] = useState(true);
  const [accent, setAccent] = useState("#36C879");
  const [msg, setMsg] = useState("");

  useEffect(() => {
    setAccent(localStorage.getItem("kaneki_accent") || "#36C879");
    if (!user) return;
    fetch(`${API}/api/settings`, { headers: authHeader() })
      .then((r) => (r.ok ? r.json() : null))
      .then((d) => {
        if (!d) return;
        setExportFormat(d.export_format);
        setAutoExpand(d.auto_expand);
      });
  }, [user]);

  async function save() {
    if (!user) {
      setMsg("Sign in to save settings");
      return;
    }
    const r = await fetch(`${API}/api/settings`, {
      method: "PUT",
      headers: { "Content-Type": "application/json", ...authHeader() },
      body: JSON.stringify({ export_format: exportFormat, auto_expand: autoExpand }),
    });
    setMsg(r.ok ? "Saved" : "Failed to save");
    localStorage.setItem("kaneki_export", exportFormat);
  }

  return (
    <div className="space-y-4 text-[13px]">
      <div>
        <span className="mb-2 block text-mute">Accent color</span>
        <div className="flex flex-wrap gap-2">
          {ACCENTS.map((id) => {
            const hex = swatchHex(id);
            return (
              <button
                key={id}
                type="button"
                aria-label={id}
                onClick={() => {
                  const next = swatchHex(id);
                  setAccent(next);
                  applyAccent(next);
                }}
                className="h-7 w-7 rounded-pill"
                style={{
                  background: swatchVar(id),
                  outline: accent.toLowerCase() === hex.toLowerCase() ? "2px solid var(--color-focus)" : "1px solid var(--color-rule)",
                  outlineOffset: "2px",
                }}
              />
            );
          })}
        </div>
      </div>
      <label className="block">
        <span className="mb-1 block text-mute">Export format</span>
        <select
          value={exportFormat}
          onChange={(e) => setExportFormat(e.target.value)}
          className="h-10 w-full rounded-card bg-secondary px-3 text-ink outline outline-2 outline-transparent outline-offset-[-3px] focus-visible:outline-[var(--color-focus)]"
        >
          <option value="json">JSON</option>
          <option value="txt">TXT</option>
          <option value="md">Markdown</option>
        </select>
      </label>
      <label className="flex items-center gap-2">
        <input type="checkbox" checked={autoExpand} onChange={(e) => setAutoExpand(e.target.checked)} />
        Auto-expand modules
      </label>
      <button type="button" onClick={save} className="h-10 w-full rounded-pill bg-ink text-[13px] font-medium text-paper">
        Save
      </button>
      {msg && <div className="text-center text-mute">{msg}</div>}
      <div className="pt-2 text-center text-[12px] text-mute">by sqwrtick</div>
    </div>
  );
}

function MessagesPanel({ user }: { user: User | null }) {
  const [items, setItems] = useState<Array<{ id: number; title: string; body: string; read: boolean }>>([]);

  useEffect(() => {
    if (!user) return;
    fetch(`${API}/api/messages`, { headers: authHeader() })
      .then((r) => (r.ok ? r.json() : []))
      .then(setItems);
  }, [user]);

  if (!user) return <div className="text-[13px] text-mute">Sign in to see search messages</div>;
  if (items.length === 0) return <div className="text-[13px] text-mute">No messages</div>;

  return (
    <div className="max-h-[360px] space-y-2 overflow-y-auto no-scrollbar">
      {items.map((m) => (
        <button
          key={m.id}
          type="button"
          className="block w-full rounded-card bg-secondary px-3 py-2 text-left"
          onClick={() => fetch(`${API}/api/messages/${m.id}/read`, { method: "POST", headers: authHeader() })}
        >
          <div className="text-[13px] font-medium">{m.title}</div>
          <div className="text-[12px] text-mute">{m.body}</div>
        </button>
      ))}
    </div>
  );
}

function AuthPanel({
  user,
  onAuthed,
  onLogout,
}: {
  user: User | null;
  onAuthed: (token: string, user: User) => void;
  onLogout: () => void;
}) {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [err, setErr] = useState("");

  async function send(path: string) {
    setErr("");
    const r = await fetch(`${API}${path}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username, password }),
    });
    const data = await r.json();
    if (!r.ok) {
      setErr(data.detail || "Error");
      return;
    }
    onAuthed(data.token, data.user);
  }

  if (user) {
    return (
      <div className="space-y-4 text-[13px]">
        <div>
          Signed in as <span className="font-medium">{user.username}</span>
        </div>
        <button type="button" onClick={onLogout} className="h-10 w-full rounded-pill bg-secondary text-ink">
          Sign out
        </button>
      </div>
    );
  }

  return (
    <div className="space-y-3">
      <label className="block">
        <span className="mb-1 block text-[13px] text-mute">Username</span>
        <input
          value={username}
          onChange={(e) => setUsername(e.target.value)}
          name="username"
          autoComplete="username"
          className="h-10 w-full rounded-card bg-secondary px-3 text-[13px] outline outline-2 outline-transparent outline-offset-[-3px] focus-visible:outline-[var(--color-focus)]"
        />
      </label>
      <label className="block">
        <span className="mb-1 block text-[13px] text-mute">Password</span>
        <input
          type="password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          name="password"
          autoComplete="current-password"
          className="h-10 w-full rounded-card bg-secondary px-3 text-[13px] outline outline-2 outline-transparent outline-offset-[-3px] focus-visible:outline-[var(--color-focus)]"
        />
      </label>
      {err && <div className="text-[12px] text-err">{String(err)}</div>}
      <div className="grid grid-cols-2 gap-2">
        <button type="button" onClick={() => send("/api/auth/login")} className="h-10 rounded-pill bg-ink text-[13px] font-medium text-paper">
          Sign in
        </button>
        <button type="button" onClick={() => send("/api/auth/register")} className="h-10 rounded-pill bg-secondary text-[13px]">
          Register
        </button>
      </div>
    </div>
  );
}
