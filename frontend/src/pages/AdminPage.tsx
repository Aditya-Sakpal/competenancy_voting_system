import { useMutation, useQuery } from "@tanstack/react-query";
import { Activity, Coins, FileText, FlaskConical, Loader2, Users } from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";

import { PageSpinner } from "@/components/common/PageSpinner";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { adminApi, apiErrorMessage } from "@/lib/api";
import { cn, titleCase } from "@/lib/utils";
import type { GeneratedQuestionPreview } from "@/types";

type Tab = "overview" | "logs" | "prompts" | "generator";

const TABS: { id: Tab; label: string; icon: typeof Activity }[] = [
  { id: "overview", label: "Overview", icon: Activity },
  { id: "logs", label: "Generation logs", icon: FileText },
  { id: "prompts", label: "Prompts", icon: FileText },
  { id: "generator", label: "Generate", icon: FlaskConical },
];

export function AdminPage() {
  const [tab, setTab] = useState<Tab>("overview");

  return (
    <div className="container max-w-6xl py-10">
      <h1 className="text-3xl font-bold tracking-tight">Admin panel</h1>
      <p className="mt-2 text-muted-foreground">
        Platform statistics, Claude usage and cost, generation logs, and prompt management.
      </p>

      <div className="mt-6 flex flex-wrap gap-1 rounded-lg bg-muted p-1">
        {TABS.map((item) => (
          <button
            key={item.id}
            onClick={() => setTab(item.id)}
            className={cn(
              "flex items-center gap-2 rounded-md px-3 py-2 text-sm font-medium transition-colors focus-ring",
              tab === item.id
                ? "bg-background text-foreground shadow-sm"
                : "text-muted-foreground hover:text-foreground",
            )}
          >
            <item.icon className="size-4" /> {item.label}
          </button>
        ))}
      </div>

      <div className="mt-6">
        {tab === "overview" && <OverviewTab />}
        {tab === "logs" && <LogsTab />}
        {tab === "prompts" && <PromptsTab />}
        {tab === "generator" && <GeneratorTab />}
      </div>
    </div>
  );
}

function OverviewTab() {
  const { data, isLoading } = useQuery({ queryKey: ["admin", "stats"], queryFn: adminApi.statistics });
  if (isLoading || !data) return <PageSpinner label="Loading statistics…" />;

  const usage = data.token_usage;
  return (
    <div className="space-y-6">
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Stat icon={Users} label="Users" value={data.total_users} />
        <Stat icon={Activity} label="Assessments" value={data.total_assessments} />
        <Stat
          icon={Activity}
          label="Completed"
          value={`${data.completed_assessments} (${data.in_progress_assessments} active)`}
        />
        <Stat
          icon={Activity}
          label="Average score"
          value={data.average_score_percentage != null ? `${data.average_score_percentage}%` : "—"}
        />
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-base">
              <Coins className="size-4" /> Claude usage &amp; cost
            </CardTitle>
          </CardHeader>
          <CardContent className="grid grid-cols-2 gap-4 text-sm">
            <Metric label="Generations" value={usage.total_generations} />
            <Metric label="Successful" value={usage.successful_generations} />
            <Metric label="Input tokens" value={usage.total_input_tokens.toLocaleString()} />
            <Metric label="Output tokens" value={usage.total_output_tokens.toLocaleString()} />
            <Metric label="Avg attempts" value={usage.average_attempts} />
            <Metric label="Duplicate rejects" value={usage.duplicate_rejections} />
            <Metric label="Fallback used" value={usage.fallback_count} />
            <Metric
              label="Est. cost"
              value={`$${usage.estimated_cost_usd.toFixed(4)}`}
              accent
            />
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Score distribution</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2">
            {Object.entries(data.score_distribution).map(([bucket, count]) => {
              const max = Math.max(1, ...Object.values(data.score_distribution));
              return (
                <div key={bucket} className="flex items-center gap-3">
                  <span className="w-16 text-xs text-muted-foreground">{bucket}%</span>
                  <div className="h-3 flex-1 overflow-hidden rounded-full bg-secondary">
                    <div
                      className="h-full rounded-full bg-primary"
                      style={{ width: `${(count / max) * 100}%` }}
                    />
                  </div>
                  <span className="w-6 text-right text-xs tabular-nums">{count}</span>
                </div>
              );
            })}
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Average score by section</CardTitle>
        </CardHeader>
        <CardContent className="grid gap-4 sm:grid-cols-3">
          {Object.entries(data.section_average_percentages).map(([section, pct]) => (
            <div key={section}>
              <p className="text-sm text-muted-foreground">{titleCase(section)}</p>
              <p className="text-2xl font-bold">{pct}%</p>
            </div>
          ))}
        </CardContent>
      </Card>
    </div>
  );
}

function LogsTab() {
  const { data, isLoading } = useQuery({ queryKey: ["admin", "logs"], queryFn: () => adminApi.generationLogs(100) });
  if (isLoading || !data) return <PageSpinner label="Loading logs…" />;
  if (data.length === 0) return <p className="text-sm text-muted-foreground">No generations logged yet.</p>;

  return (
    <Card>
      <CardContent className="overflow-x-auto p-0">
        <table className="w-full text-sm">
          <thead className="border-b border-border text-left text-xs uppercase text-muted-foreground">
            <tr>
              <th className="p-3">Time</th>
              <th className="p-3">Section</th>
              <th className="p-3">Difficulty</th>
              <th className="p-3">Attempts</th>
              <th className="p-3">Tokens</th>
              <th className="p-3">Cost</th>
              <th className="p-3">Latency</th>
              <th className="p-3">Status</th>
            </tr>
          </thead>
          <tbody>
            {data.map((log) => (
              <tr key={log.id} className="border-b border-border/50">
                <td className="p-3 text-xs text-muted-foreground">
                  {new Date(log.created_at).toLocaleString()}
                </td>
                <td className="p-3">{titleCase(log.section)}</td>
                <td className="p-3">{titleCase(log.requested_difficulty)}</td>
                <td className="p-3 tabular-nums">{log.attempts}</td>
                <td className="p-3 tabular-nums">
                  {log.input_tokens}/{log.output_tokens}
                </td>
                <td className="p-3 tabular-nums">${log.estimated_cost_usd.toFixed(5)}</td>
                <td className="p-3 tabular-nums">{log.latency_ms} ms</td>
                <td className="p-3">
                  {log.used_fallback ? (
                    <Badge variant="outline">fallback</Badge>
                  ) : log.success ? (
                    <Badge variant="success">ok</Badge>
                  ) : (
                    <Badge variant="destructive">failed</Badge>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </CardContent>
    </Card>
  );
}

function PromptsTab() {
  const { data, isLoading } = useQuery({ queryKey: ["admin", "prompts"], queryFn: adminApi.prompts });
  if (isLoading || !data) return <PageSpinner label="Loading prompts…" />;

  return (
    <div className="space-y-4">
      {data.map((prompt) => (
        <Card key={prompt.id}>
          <CardHeader className="pb-3">
            <div className="flex flex-wrap items-center gap-2">
              <CardTitle className="text-base">{prompt.name}</CardTitle>
              <Badge variant="secondary">v{prompt.version}</Badge>
              {prompt.section && <Badge variant="outline">{titleCase(prompt.section)}</Badge>}
              {prompt.is_active && <Badge variant="success">active</Badge>}
            </div>
          </CardHeader>
          <CardContent className="space-y-2">
            {prompt.notes && <p className="text-sm text-muted-foreground">{prompt.notes}</p>}
            <details className="text-xs">
              <summary className="cursor-pointer font-medium text-muted-foreground">
                System prompt
              </summary>
              <pre className="mt-2 max-h-48 overflow-auto whitespace-pre-wrap rounded-md bg-muted p-3">
                {prompt.system_prompt}
              </pre>
            </details>
          </CardContent>
        </Card>
      ))}
    </div>
  );
}

function GeneratorTab() {
  const [section, setSection] = useState("civic_knowledge");
  const [difficulty, setDifficulty] = useState("medium");
  const [category, setCategory] = useState("");
  const [preview, setPreview] = useState<GeneratedQuestionPreview | null>(null);

  const mutation = useMutation({
    mutationFn: () =>
      adminApi.generateQuestion({ section, difficulty, category: category || undefined }),
    onSuccess: (data) => setPreview(data),
    onError: (error) => toast.error(apiErrorMessage(error, "Generation failed.")),
  });

  return (
    <div className="grid gap-6 lg:grid-cols-2">
      <Card>
        <CardHeader>
          <CardTitle className="text-base">Generate a question</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="space-y-1.5">
            <Label>Section</Label>
            <select
              value={section}
              onChange={(e) => setSection(e.target.value)}
              className="h-10 w-full rounded-md border border-input bg-background px-3 text-sm focus-ring"
            >
              <option value="civic_knowledge">Civic Knowledge</option>
              <option value="policy_reasoning">Policy Reasoning</option>
              <option value="critical_thinking">Critical Thinking</option>
            </select>
          </div>
          <div className="space-y-1.5">
            <Label>Difficulty</Label>
            <select
              value={difficulty}
              onChange={(e) => setDifficulty(e.target.value)}
              className="h-10 w-full rounded-md border border-input bg-background px-3 text-sm focus-ring"
            >
              {["easy", "medium", "hard", "expert"].map((d) => (
                <option key={d} value={d}>
                  {titleCase(d)}
                </option>
              ))}
            </select>
          </div>
          <div className="space-y-1.5">
            <Label>Category (optional)</Label>
            <Input
              value={category}
              onChange={(e) => setCategory(e.target.value)}
              placeholder="e.g. Taxation"
            />
          </div>
          <Button onClick={() => mutation.mutate()} disabled={mutation.isPending} className="w-full">
            {mutation.isPending && <Loader2 className="animate-spin" />} Generate
          </Button>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Preview</CardTitle>
        </CardHeader>
        <CardContent>
          {preview ? (
            <div className="space-y-3 text-sm">
              <div className="flex flex-wrap gap-2">
                <Badge variant="outline">{preview.category}</Badge>
                <Badge variant="secondary">{titleCase(preview.difficulty)}</Badge>
                {preview.used_fallback && <Badge variant="outline">offline fallback</Badge>}
                <Badge>{preview.attempts} attempt(s)</Badge>
              </div>
              <p className="font-medium">{preview.question_text}</p>
              <ul className="space-y-1">
                {preview.options.map((option, index) => (
                  <li
                    key={index}
                    className={cn(
                      "rounded-md border p-2",
                      index === preview.correct_option
                        ? "border-success/50 bg-success/10"
                        : "border-border",
                    )}
                  >
                    {String.fromCharCode(65 + index)}. {option}
                  </li>
                ))}
              </ul>
              <div className="rounded-md bg-muted/50 p-3">
                <p className="font-medium">Explanation</p>
                <p className="mt-1 text-muted-foreground">{preview.explanation}</p>
              </div>
            </div>
          ) : (
            <p className="text-sm text-muted-foreground">
              Generate a question to preview it here (with the answer key).
            </p>
          )}
        </CardContent>
      </Card>
    </div>
  );
}

function Stat({ icon: Icon, label, value }: { icon: typeof Activity; label: string; value: string | number }) {
  return (
    <Card>
      <CardContent className="flex items-center gap-3 p-5">
        <span className="flex size-10 items-center justify-center rounded-lg bg-accent text-accent-foreground">
          <Icon className="size-5" />
        </span>
        <div>
          <p className="text-xs text-muted-foreground">{label}</p>
          <p className="text-lg font-bold leading-tight">{value}</p>
        </div>
      </CardContent>
    </Card>
  );
}

function Metric({ label, value, accent = false }: { label: string; value: string | number; accent?: boolean }) {
  return (
    <div>
      <p className="text-xs text-muted-foreground">{label}</p>
      <p className={cn("text-lg font-bold", accent && "text-primary")}>{value}</p>
    </div>
  );
}
