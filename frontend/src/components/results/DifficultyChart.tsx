import { Bar, BarChart, CartesianGrid, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

import { titleCase } from "@/lib/utils";
import type { ScoreResponse } from "@/types";

const ORDER = ["easy", "medium", "hard", "expert"];
const COLORS: Record<string, string> = {
  easy: "#10b981",
  medium: "#0ea5e9",
  hard: "#f59e0b",
  expert: "#f43f5e",
};

/** Stacked-feel bar chart of attempted vs. correct answers per difficulty. */
export function DifficultyChart({ distribution }: { distribution: ScoreResponse["difficulty_distribution"] }) {
  const data = ORDER.filter((key) => (distribution[key]?.attempted ?? 0) > 0).map((key) => ({
    difficulty: titleCase(key),
    key,
    attempted: distribution[key]?.attempted ?? 0,
    correct: distribution[key]?.correct ?? 0,
  }));

  if (data.length === 0) {
    return <p className="text-sm text-muted-foreground">No difficulty data available.</p>;
  }

  return (
    <ResponsiveContainer width="100%" height={240}>
      <BarChart data={data} margin={{ top: 8, right: 8, left: -16, bottom: 0 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" vertical={false} />
        <XAxis dataKey="difficulty" tick={{ fill: "hsl(var(--muted-foreground))", fontSize: 12 }} />
        <YAxis allowDecimals={false} tick={{ fill: "hsl(var(--muted-foreground))", fontSize: 12 }} />
        <Tooltip
          contentStyle={{
            background: "hsl(var(--card))",
            border: "1px solid hsl(var(--border))",
            borderRadius: 8,
            color: "hsl(var(--card-foreground))",
          }}
          cursor={{ fill: "hsl(var(--muted))", opacity: 0.3 }}
        />
        <Bar dataKey="attempted" name="Attempted" radius={[4, 4, 0, 0]} fillOpacity={0.35}>
          {data.map((entry) => (
            <Cell key={entry.key} fill={COLORS[entry.key]} />
          ))}
        </Bar>
        <Bar dataKey="correct" name="Correct" radius={[4, 4, 0, 0]}>
          {data.map((entry) => (
            <Cell key={entry.key} fill={COLORS[entry.key]} />
          ))}
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  );
}
