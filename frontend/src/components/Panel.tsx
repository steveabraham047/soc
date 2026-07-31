import type { ReactNode } from "react";

interface PanelProps {
  title?: string;
  action?: ReactNode;
  children: ReactNode;
  className?: string;
}

export default function Panel({ title, action, children, className = "" }: PanelProps) {
  return (
    <section className={`rounded-2xl border border-slate-800 bg-slate-900/60 p-6 shadow-xl shadow-black/10 ${className}`}>
      {(title || action) && (
        <div className="mb-4 flex items-center justify-between">
          {title && <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-300">{title}</h2>}
          {action}
        </div>
      )}
      {children}
    </section>
  );
}
