import { useEffect, useRef, useState } from "react";
import { Bell, BellRing, Circle } from "lucide-react";
import { notificationStore, useNotifications, summarize } from "../lib/notifications";

/**
 * Live-notification bell. Shows unseen count from the SSE stream; opens a
 * popover with the recent items. Marks everything seen on open.
 */
export default function NotificationBell() {
  const { items, connected } = useNotifications();
  const [open, setOpen] = useState(false);
  const panelRef = useRef<HTMLDivElement>(null);

  const unseen = items.filter((n) => !n.seen).length;

  useEffect(() => {
    if (!open) return;
    const onClick = (e: MouseEvent) => {
      if (panelRef.current && !panelRef.current.contains(e.target as Node)) {
        setOpen(false);
      }
    };
    document.addEventListener("mousedown", onClick);
    return () => document.removeEventListener("mousedown", onClick);
  }, [open]);

  function toggle() {
    const next = !open;
    setOpen(next);
    if (next && unseen > 0) notificationStore.markAllSeen();
  }

  return (
    <div className="relative">
      <button
        onClick={toggle}
        className="p-2 rounded-lg text-slate-300 hover:bg-white/5 hover:text-slate-100 relative"
        title={connected ? "Live · new events stream in" : "Reconnecting…"}
      >
        {unseen > 0 ? <BellRing className="w-4 h-4" /> : <Bell className="w-4 h-4" />}
        {unseen > 0 && (
          <span
            className="absolute -top-0.5 -right-0.5 text-[10px] font-semibold min-w-[16px] h-4 px-1 rounded-full grid place-items-center text-ink-950"
            style={{ backgroundColor: "var(--industry-primary, #0EA5E9)" }}
          >
            {unseen > 9 ? "9+" : unseen}
          </span>
        )}
        <Circle
          className={`w-2 h-2 absolute bottom-0 right-0 ${
            connected ? "text-emerald-400" : "text-slate-500"
          }`}
          fill="currentColor"
        />
      </button>

      {open && (
        <div
          ref={panelRef}
          className="absolute right-0 mt-2 w-80 rounded-xl border border-white/10 bg-ink-900/95 backdrop-blur-xl shadow-2xl z-50 max-h-96 overflow-hidden"
        >
          <div className="px-3 py-2 border-b border-white/5 flex items-center justify-between">
            <div className="text-sm font-semibold text-slate-100">Notifications</div>
            <div className={`text-[10px] uppercase tracking-widest ${connected ? "text-emerald-400" : "text-slate-500"}`}>
              {connected ? "Live" : "Offline"}
            </div>
          </div>
          <div className="overflow-y-auto max-h-80">
            {items.length === 0 ? (
              <div className="p-4 text-xs text-slate-400 text-center">
                No notifications yet. Admin activity (invites, role changes, new plants) will appear here in real time.
              </div>
            ) : (
              items.map((n) => (
                <div key={n.id} className="px-3 py-2 border-b border-white/5 last:border-b-0">
                  <div className="text-sm text-slate-200">{summarize(n)}</div>
                  <div className="text-[10px] text-slate-500 mt-0.5 flex items-center gap-2">
                    <span>{n.event}</span>
                    <span>·</span>
                    <span>{new Date(n.ts * 1000).toLocaleString()}</span>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      )}
    </div>
  );
}
