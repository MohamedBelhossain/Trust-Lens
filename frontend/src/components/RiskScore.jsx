import { RadialBar, RadialBarChart, ResponsiveContainer } from "recharts";

const colorFor = (level) => ({ HIGH: "#fb7185", MEDIUM: "#fbbf24", LOW: "#2dd4bf" }[level] || "#64748b");

export default function RiskScore({ score, level, compact = false }) {
  if (score == null) return <div className="grid size-36 place-items-center rounded-full border border-slate-700 text-center text-sm text-slate-400">No score</div>;
  const color = colorFor(level);
  const data = [{ name: "risk", value: Math.max(0, Math.min(100, score)), fill: color }];
  return (
    <div className={`relative ${compact ? "size-32" : "size-44"}`} aria-label={`Risk score ${score} out of 100, ${level} risk`}>
      <ResponsiveContainer width="100%" height="100%">
        <RadialBarChart data={data} startAngle={90} endAngle={-270} innerRadius="78%" outerRadius="96%" barSize={compact ? 11 : 13}>
          <RadialBar background={{ fill: "#1e293b" }} dataKey="value" cornerRadius={20} />
        </RadialBarChart>
      </ResponsiveContainer>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className={`${compact ? "text-3xl" : "text-5xl"} font-semibold tracking-tight text-slate-100`}>{score}</span>
        <span className="mt-1 text-[10px] font-bold uppercase tracking-[.2em]" style={{ color }}>{level || "UNKNOWN"} RISK</span>
      </div>
    </div>
  );
}
