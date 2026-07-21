import { ReactNode } from "react";
import { motion } from "framer-motion";

type Props = {
  label: string;
  value: ReactNode;
  hint?: string;
  icon?: ReactNode;
  accent?: "cyan" | "violet" | "amber" | "green" | "red";
};

const accents: Record<NonNullable<Props["accent"]>, string> = {
  cyan: "from-cyan-400/20 to-cyan-500/0 text-cyan-300",
  violet: "from-violet-400/20 to-violet-500/0 text-violet-300",
  amber: "from-amber-400/20 to-amber-500/0 text-amber-300",
  green: "from-emerald-400/20 to-emerald-500/0 text-emerald-300",
  red: "from-rose-400/20 to-rose-500/0 text-rose-300",
};

export default function KpiCard({ label, value, hint, icon, accent = "cyan" }: Props) {
  return (
    <motion.div
      whileHover={{ y: -2 }}
      className="card relative overflow-hidden"
    >
      <div className={`absolute inset-x-0 top-0 h-24 bg-gradient-to-b ${accents[accent]} pointer-events-none`} />
      <div className="relative flex items-start gap-3">
        {icon && <div className="text-slate-300">{icon}</div>}
        <div className="flex-1">
          <div className="label-xs">{label}</div>
          <div className="mt-2 text-3xl font-extrabold tracking-tight text-slate-100">{value}</div>
          {hint && <div className="mt-1 text-xs text-slate-400">{hint}</div>}
        </div>
      </div>
    </motion.div>
  );
}
