import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function riskColor(risk: number | string) {
  if (typeof risk === "string") {
    if (risk === "Critical") return "pill-red";
    if (risk === "High") return "pill-amber";
    if (risk === "Medium") return "pill-violet";
    return "pill-green";
  }
  if (risk >= 0.6) return "pill-red";
  if (risk >= 0.35) return "pill-amber";
  if (risk >= 0.2) return "pill-violet";
  return "pill-green";
}

export function healthColor(h: number) {
  if (h < 50) return "text-rose-400";
  if (h < 70) return "text-amber-400";
  if (h < 85) return "text-cyan-300";
  return "text-emerald-400";
}

export function fmtDate(iso: string) {
  try {
    return new Date(iso).toLocaleDateString(undefined, { year: "numeric", month: "short", day: "2-digit" });
  } catch {
    return iso;
  }
}
