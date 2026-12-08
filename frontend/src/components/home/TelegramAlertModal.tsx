"use client";

import React, { useEffect, useState } from "react";
import { Bell, Send, X, CheckCircle2 } from "lucide-react";
import { API_BASE_URL } from "@/config/api";

export const TelegramAlertModal: React.FC<{ open: boolean; onClose: () => void }> = ({ open, onClose }) => {
  const [token, setToken] = useState("");
  const [chatId, setChatId] = useState("");
  const [enabled, setEnabled] = useState(true);
  const [status, setStatus] = useState<any>(null);
  const [msg, setMsg] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!open) return;
    fetch(`${API_BASE_URL}/api/v1/notifications/telegram/status`)
      .then((r) => r.json())
      .then((j) => {
        if (j.success && j.data) {
          setStatus(j.data);
          setChatId(j.data.chat_id || "");
          setEnabled(j.data.enabled ?? true);
        }
      })
      .catch(() => {});
  }, [open]);

  if (!open) return null;

  const handleSave = async () => {
    setBusy(true);
    setMsg("");
    try {
      const r = await fetch(`${API_BASE_URL}/api/v1/notifications/telegram/config`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ bot_token: token, chat_id: chatId, enabled }),
      });
      const j = await r.json();
      if (j.success) {
        setStatus(j.data);
        setToken("");
        setMsg("Đã lưu cấu hình Telegram.");
      }
    } finally {
      setBusy(false);
    }
  };

  const handleTest = async () => {
    setBusy(true);
    setMsg("");
    try {
      const r = await fetch(`${API_BASE_URL}/api/v1/notifications/telegram/test`, { method: "POST" });
      const j = await r.json();
      setMsg(j.success ? "Đã gửi tin nhắn thử thành công!" : j.error?.message || "Gửi thất bại.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 bg-slate-900/50 backdrop-blur-xs flex items-center justify-center p-4">
      <div className="bg-white rounded-2xl border border-slate-200 shadow-xl w-full max-w-md p-5 space-y-4">
        <div className="flex items-center justify-between pb-3 border-b border-slate-100">
          <div className="flex items-center gap-2 font-bold text-slate-900">
            <Bell className="w-4 h-4 text-sky-600" /> Cảnh Báo Telegram (5/6 &amp; 6/6 Thực Chiến)
          </div>
          <button onClick={onClose} className="p-1 rounded-lg hover:bg-slate-100 cursor-pointer"><X className="w-4 h-4" /></button>
        </div>

        {status?.configured && (
          <div className="flex items-center gap-2 text-xs bg-emerald-50 border border-emerald-200 text-emerald-900 rounded-xl px-3 py-2">
            <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />
            <span>Đã cấu hình: <code>{status.masked_token}</code> (Chat {status.chat_id})</span>
          </div>
        )}

        <div className="space-y-3 text-xs">
          <div>
            <label className="block font-semibold text-slate-700 mb-1">Bot Token (để trống nếu giữ nguyên)</label>
            <input type="password" value={token} onChange={(e) => setToken(e.target.value)} placeholder="123456:ABC-DEF..." className="w-full rounded-xl border border-slate-300 px-3 py-2 font-mono" />
          </div>
          <div>
            <label className="block font-semibold text-slate-700 mb-1">Chat ID</label>
            <input value={chatId} onChange={(e) => setChatId(e.target.value)} placeholder="VD: 123456789" className="w-full rounded-xl border border-slate-300 px-3 py-2 font-mono" />
          </div>
          <label className="flex items-center gap-2 font-medium text-slate-700 cursor-pointer">
            <input type="checkbox" checked={enabled} onChange={(e) => setEnabled(e.target.checked)} className="rounded" />
            Bật tự động báo khi thực chiến 18:35 trúng 5/6 hoặc 6/6
          </label>
        </div>

        {msg && <p className="text-xs font-semibold text-sky-800">{msg}</p>}

        <div className="flex items-center justify-end gap-2 pt-2 border-t border-slate-100">
          <button disabled={busy} onClick={handleTest} className="px-3 py-2 rounded-xl bg-sky-50 hover:bg-sky-100 text-sky-900 border border-sky-200 text-xs font-bold flex items-center gap-1 cursor-pointer">
            <Send className="w-3.5 h-3.5" /> Gửi thử
          </button>
          <button disabled={busy} onClick={handleSave} className="px-4 py-2 rounded-xl bg-slate-900 hover:bg-slate-800 text-white text-xs font-bold cursor-pointer">
            Lưu cấu hình
          </button>
        </div>
      </div>
    </div>
  );
};
