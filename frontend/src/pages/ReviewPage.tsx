import { useQuery } from "@tanstack/react-query";
import { CheckCircle2, ChevronLeft, GraduationCap, XCircle } from "lucide-react";
import { useNavigate } from "react-router-dom";

import { PageSpinner } from "@/components/common/PageSpinner";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { apiErrorMessage, assessmentApi } from "@/lib/api";
import { cn, titleCase } from "@/lib/utils";
import type { ReviewQuestion } from "@/types";

const LETTERS = ["A", "B", "C", "D"];

export function ReviewPage() {
  const navigate = useNavigate();
  const { data, isLoading, isError, error } = useQuery({
    queryKey: ["review"],
    queryFn: assessmentApi.review,
  });

  if (isLoading) return <PageSpinner label="Loading the review…" />;
  if (isError || !data) {
    return (
      <div className="container py-16 text-center">
        <p className="text-muted-foreground">{apiErrorMessage(error, "Review unavailable.")}</p>
        <Button className="mt-4" onClick={() => navigate("/results")}>
          Back to results
        </Button>
      </div>
    );
  }

  return (
    <div className="container max-w-3xl py-10">
      <Button variant="ghost" size="sm" onClick={() => navigate("/results")} className="mb-4">
        <ChevronLeft /> Back to results
      </Button>
      <h1 className="text-3xl font-bold tracking-tight">Question review</h1>
      <p className="mt-2 text-muted-foreground">
        Every question with the correct answer and an explanation.
      </p>

      <div className="mt-6 space-y-5">
        {data.questions.map((question, index) => (
          <ReviewCard key={question.id} question={question} index={index} />
        ))}
      </div>
    </div>
  );
}

function ReviewCard({ question, index }: { question: ReviewQuestion; index: number }) {
  return (
    <Card>
      <CardHeader className="space-y-2">
        <div className="flex flex-wrap items-center gap-2">
          <Badge variant={question.is_correct ? "success" : "destructive"}>
            {question.is_correct ? "Correct" : "Incorrect"}
          </Badge>
          <Badge variant="outline">{question.section_display}</Badge>
          <Badge variant="secondary">{titleCase(question.difficulty)}</Badge>
          <span className="ml-auto text-xs text-muted-foreground">
            Q{index + 1} · {question.points_awarded} pts
          </span>
        </div>
        <h2 className="text-base font-semibold leading-snug">{question.question_text}</h2>
      </CardHeader>
      <CardContent className="space-y-4">
        <ul className="space-y-2">
          {question.options.map((option, optionIndex) => {
            const isCorrect = optionIndex === question.correct_option;
            const isSelected = optionIndex === question.selected_option;
            const wrongSelection = isSelected && !isCorrect;
            return (
              <li
                key={optionIndex}
                className={cn(
                  "flex items-center gap-3 rounded-md border p-3 text-sm",
                  isCorrect && "border-success/50 bg-success/10",
                  wrongSelection && "border-destructive/50 bg-destructive/10",
                  !isCorrect && !wrongSelection && "border-border",
                )}
              >
                <span className="flex size-6 shrink-0 items-center justify-center rounded border text-xs font-semibold">
                  {LETTERS[optionIndex]}
                </span>
                <span className="flex-1">{option}</span>
                {isCorrect && <CheckCircle2 className="size-4 text-success" />}
                {wrongSelection && <XCircle className="size-4 text-destructive" />}
              </li>
            );
          })}
        </ul>

        <div className="rounded-md bg-muted/50 p-4 text-sm">
          <p className="font-medium">Explanation</p>
          <p className="mt-1 text-muted-foreground">{question.explanation}</p>
        </div>

        <p className="flex items-start gap-2 text-xs text-muted-foreground">
          <GraduationCap className="mt-0.5 size-4 shrink-0" />
          <span>
            <span className="font-medium">Learning objective:</span> {question.learning_objective}
          </span>
        </p>
      </CardContent>
    </Card>
  );
}
