import { useQuery } from "@tanstack/react-query";
import { motion } from "framer-motion";
import { Award, BookOpen, CheckCircle2, Clock, RefreshCw, Target, TrendingUp } from "lucide-react";
import { useNavigate } from "react-router-dom";
import { toast } from "sonner";

import { PageSpinner } from "@/components/common/PageSpinner";
import { CompetencyRadar } from "@/components/results/CompetencyRadar";
import { DifficultyChart } from "@/components/results/DifficultyChart";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import { apiErrorMessage, assessmentApi } from "@/lib/api";
import { formatDuration } from "@/lib/utils";

export function ResultsPage() {
  const navigate = useNavigate();
  const { data, isLoading, isError, error } = useQuery({
    queryKey: ["results"],
    queryFn: assessmentApi.results,
  });

  async function takeAgain() {
    try {
      await assessmentApi.start();
      navigate("/assessment");
    } catch (err) {
      toast.error(apiErrorMessage(err, "Could not start a new assessment."));
    }
  }

  if (isLoading) return <PageSpinner label="Loading your results…" />;
  if (isError || !data) {
    return (
      <div className="container py-16 text-center">
        <p className="text-muted-foreground">{apiErrorMessage(error, "No results available yet.")}</p>
        <Button className="mt-4" onClick={() => navigate("/instructions")}>
          Start an assessment
        </Button>
      </div>
    );
  }

  return (
    <div className="container max-w-5xl py-10">
      <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }}>
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <p className="text-sm font-medium text-muted-foreground">Your results</p>
            <h1 className="text-3xl font-bold tracking-tight">Competency Report</h1>
          </div>
          <div className="flex gap-2">
            <Button variant="outline" onClick={() => navigate("/review")}>
              <BookOpen /> Review answers
            </Button>
            <Button onClick={takeAgain}>
              <RefreshCw /> Take again
            </Button>
          </div>
        </div>
      </motion.div>

      {/* Headline stats. */}
      <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard
          icon={Award}
          label="Competency level"
          value={data.competency_level}
          accent
        />
        <StatCard icon={Target} label="Overall score" value={`${data.percentage.toFixed(0)}%`} />
        <StatCard
          icon={CheckCircle2}
          label="Correct"
          value={`${data.correct_count} / ${data.total_questions}`}
        />
        <StatCard
          icon={Clock}
          label="Completion time"
          value={formatDuration(data.completion_time_seconds)}
        />
      </div>

      {/* Charts. */}
      <div className="mt-6 grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Section performance</CardTitle>
          </CardHeader>
          <CardContent>
            <CompetencyRadar sections={data.section_scores} />
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Performance by difficulty</CardTitle>
          </CardHeader>
          <CardContent>
            <DifficultyChart distribution={data.difficulty_distribution} />
          </CardContent>
        </Card>
      </div>

      {/* Section breakdown. */}
      <div className="mt-6 grid gap-4 md:grid-cols-3">
        {data.section_scores.map((section) => (
          <Card key={section.section}>
            <CardHeader className="pb-3">
              <CardTitle className="text-sm">{section.section_display}</CardTitle>
            </CardHeader>
            <CardContent className="space-y-2">
              <div className="flex items-baseline justify-between">
                <span className="text-2xl font-bold">{section.percentage.toFixed(0)}%</span>
                <span className="text-xs text-muted-foreground">
                  {section.correct}/{section.total} correct · {section.raw}/{section.max} pts
                </span>
              </div>
              <Progress value={section.percentage} />
            </CardContent>
          </Card>
        ))}
      </div>

      {/* Strengths & weaknesses. */}
      <div className="mt-6 grid gap-4 md:grid-cols-2">
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="flex items-center gap-2 text-base">
              <TrendingUp className="size-4 text-success" /> Strengths
            </CardTitle>
          </CardHeader>
          <CardContent className="flex flex-wrap gap-2">
            {data.strengths.length ? (
              data.strengths.map((s) => (
                <Badge key={s} variant="success">
                  {s}
                </Badge>
              ))
            ) : (
              <p className="text-sm text-muted-foreground">
                Keep practising to build standout strengths.
              </p>
            )}
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="flex items-center gap-2 text-base">
              <Target className="size-4 text-amber-500" /> Areas to grow
            </CardTitle>
          </CardHeader>
          <CardContent className="flex flex-wrap gap-2">
            {data.weaknesses.length ? (
              data.weaknesses.map((w) => (
                <Badge key={w} variant="outline">
                  {w}
                </Badge>
              ))
            ) : (
              <p className="text-sm text-muted-foreground">No notable weak areas — nicely balanced!</p>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}

function StatCard({
  icon: Icon,
  label,
  value,
  accent = false,
}: {
  icon: typeof Award;
  label: string;
  value: string;
  accent?: boolean;
}) {
  return (
    <Card className={accent ? "border-primary/40 bg-primary/5" : undefined}>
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
