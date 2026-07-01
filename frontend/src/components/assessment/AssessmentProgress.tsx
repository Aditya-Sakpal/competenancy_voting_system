import { AlarmClock } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Progress } from "@/components/ui/progress";
import { cn, formatClock, titleCase } from "@/lib/utils";
import type { Difficulty, ProgressInfo } from "@/types";

const DIFFICULTY_VARIANT: Record<Difficulty, "easy" | "medium" | "hard" | "expert"> = {
  easy: "easy",
  medium: "medium",
  hard: "hard",
  expert: "expert",
};

interface AssessmentProgressProps {
  progress: ProgressInfo;
  /** Live seconds remaining in the current section (client countdown). */
  secondsRemaining: number;
}

/** Header showing section dots, overall progress, difficulty, and the section timer. */
export function AssessmentProgress({ progress, secondsRemaining }: AssessmentProgressProps) {
  const overallPct = (progress.overall_answered / progress.overall_total) * 100;
  const limit = progress.section_time_limit_seconds || 1;
  const timePct = (secondsRemaining / limit) * 100;
  const isLow = secondsRemaining <= 30;

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <Badge variant="secondary">
            Section {progress.section_number} of {progress.total_sections}
          </Badge>
          <span className="text-sm font-medium">{progress.section_display}</span>
        </div>
        <div className="flex items-center gap-3">
          <Badge variant={DIFFICULTY_VARIANT[progress.current_difficulty]}>
            {titleCase(progress.current_difficulty)}
          </Badge>
          <span
            aria-live="polite"
            aria-label={`${secondsRemaining} seconds remaining in this section`}
            className={cn(
              "flex items-center gap-1.5 text-sm font-semibold tabular-nums transition-colors",
              isLow ? "text-destructive" : "text-muted-foreground",
            )}
          >
            <AlarmClock className={cn("size-4", isLow && "animate-pulse")} />
            {formatClock(secondsRemaining * 1000)}
          </span>
        </div>
      </div>

      {/* Section time remaining. */}
      <Progress
        value={timePct}
        indicatorClassName={cn(
          "transition-colors",
          isLow ? "bg-destructive" : secondsRemaining <= 60 ? "bg-amber-500" : "bg-primary",
        )}
      />

      <div className="space-y-1.5">
        <Progress value={overallPct} className="h-1.5" />
        <div className="flex justify-between text-xs text-muted-foreground">
          <span>
            Question {progress.question_number_in_section} of {progress.questions_per_section} in
            this section
          </span>
          <span>3-minute limit per section</span>
        </div>
      </div>

      {/* Section step indicator. */}
      <div className="flex gap-2">
        {Array.from({ length: progress.total_sections }).map((_, index) => (
          <div
            key={index}
            className={cn(
              "h-1.5 flex-1 rounded-full transition-colors",
              index + 1 < progress.section_number
                ? "bg-success"
                : index + 1 === progress.section_number
                  ? "bg-primary"
                  : "bg-secondary",
            )}
          />
        ))}
      </div>
    </div>
  );
}
