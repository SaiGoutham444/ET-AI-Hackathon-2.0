export default function ConfidenceBadge({ value }: { value: number }) {
  const pct = Math.round(value * 100);
  const tone = pct >= 80 ? "pill-green" : pct >= 60 ? "pill-cyan" : pct >= 40 ? "pill-amber" : "pill-red";
  return <span className={tone}>Confidence {pct}%</span>;
}
