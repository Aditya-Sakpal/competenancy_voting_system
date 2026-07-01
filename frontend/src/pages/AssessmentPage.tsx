import { AnimatePresence, motion } from "framer-motion";
import { ArrowRight, Loader2 } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { toast } from "sonner";

import { AssessmentProgress } from "@/components/assessment/AssessmentProgress";
import { OptionList } from "@/components/assessment/OptionList";
import { QuestionSkeleton } from "@/components/assessment/QuestionSkeleton";
import { PageSpinner } from "@/components/common/PageSpinner";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { useElapsed } from "@/hooks/useElapsed";
import { apiErrorMessage, assessmentApi } from "@/lib/api";
import { titleCase } from "@/lib/utils";
import type { ProgressInfo, QuestionPublic } from "@/types";

type Phase = "loading" | "ready" | "submitting" | "generating" | "finishing";

export function AssessmentPage() {
  const navigate = useNavigate();
  const [phase, setPhase] = useState<Phase>("loading");
  const [question, setQuestion] = useState<QuestionPublic | null>(null);
  const [progress, setProgress] = useState<ProgressInfo | null>(null);
  const [selected, setSelected] = useState<number | null>(null);
  // Seconds left in the current section — seeded from the server (authoritative)
  // on each question, ticked down locally, and reset when the section changes.
  const [secondsRemaining, setSecondsRemaining] = useState(0);
  const { read } = useElapsed(question?.id ?? "none");
  // Guards React 18/19 StrictMode double-invocation of the bootstrap effect.
  const bootstrapped = useRef(false);
  // Ensures the section-timeout handler fires at most once per question.
  const timedOut = useRef(false);

  // Display a freshly-loaded question and (re)seed the section countdown from
  // the server's authoritative remaining time.
  const showQuestion = useCallback((q: QuestionPublic, p: ProgressInfo | null) => {
    setQuestion(q);
    setProgress(p);
    setSelected(null);
    setSecondsRemaining(p?.section_seconds_remaining ?? 0);
    timedOut.current = false;
    setPhase("ready");
  }, []);

  const finishAssessment = useCallback(async () => {
    setPhase("finishing");
    try {
      await assessmentApi.finish();
      navigate("/results", { replace: true });
    } catch (error) {
      toast.error(apiErrorMessage(error, "Could not finalise the assessment."));
      setPhase("ready");
    }
  }, [navigate]);

  // Initial load / resume.
  useEffect(() => {
    if (bootstrapped.current) return;
    bootstrapped.current = true;

    (async () => {
      try {
        let current = await assessmentApi.current();
        if (!current.question && !current.is_complete) {
          current = await assessmentApi.next();
        }
        if (current.is_complete || !current.question) {
          await finishAssessment();
          return;
        }
        showQuestion(current.question, current.progress);
      } catch (error) {
        toast.error(apiErrorMessage(error, "Could not load the assessment."));
        navigate("/instructions", { replace: true });
      }
    })();
  }, [finishAssessment, navigate, showQuestion]);

  const submitAnswer = useCallback(async () => {
    if (selected === null || !question || phase !== "ready") return;
    setPhase("submitting");
    try {
      const result = await assessmentApi.answer({
        question_id: question.id,
        selected_option: selected,
        time_taken_ms: read(),
      });

      if (result.is_assessment_complete) {
        await finishAssessment();
        return;
      }

      setPhase("generating");
      const next = await assessmentApi.next();
      if (next.is_complete || !next.question) {
        await finishAssessment();
        return;
      }
      showQuestion(next.question, next.progress);
    } catch (error) {
      toast.error(apiErrorMessage(error, "Could not submit your answer."));
      setPhase("ready");
    }
  }, [selected, question, phase, read, finishAssessment, showQuestion]);

  // Called when the section countdown reaches zero: ask the server to close the
  // section and advance (the server re-checks the deadline).
  const handleTimeout = useCallback(async () => {
    if (timedOut.current || phase !== "ready") return;
    timedOut.current = true;
    setPhase("generating");
    try {
      const res = await assessmentApi.skipSection();
      if (res.is_complete || !res.question) {
        await finishAssessment();
        return;
      }
      const movedOn = res.progress?.section_display ?? "the next section";
      showQuestion(res.question, res.progress);
      toast.info(`Time's up — moving on to ${movedOn}.`);
    } catch (error) {
      toast.error(apiErrorMessage(error, "Could not advance after the time limit."));
      setPhase("ready");
    }
  }, [phase, finishAssessment, showQuestion]);

  // Keyboard shortcuts: 1–4 to select, Enter to continue.
  useEffect(() => {
    function onKey(event: KeyboardEvent) {
      if (phase !== "ready" || !question) return;
      if (["1", "2", "3", "4"].includes(event.key)) {
        const index = Number(event.key) - 1;
        if (index < question.options.length) setSelected(index);
      } else if (event.key === "Enter" && selected !== null) {
        void submitAnswer();
      }
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [phase, question, selected, submitAnswer]);

  // Section countdown — only ticks while a question is on screen.
  useEffect(() => {
    if (phase !== "ready") return;
    const interval = window.setInterval(() => {
      setSecondsRemaining((prev) => (prev > 0 ? prev - 1 : 0));
    }, 1000);
    return () => window.clearInterval(interval);
  }, [phase]);

  // When the countdown hits zero, close the section.
  useEffect(() => {
    if (phase === "ready" && secondsRemaining <= 0 && question && !timedOut.current) {
      void handleTimeout();
    }
  }, [phase, secondsRemaining, question, handleTimeout]);

  if (phase === "loading") return <PageSpinner label="Preparing your assessment…" />;
  if (phase === "finishing") return <PageSpinner label="Scoring your responses…" />;

  return (
    <div className="container max-w-3xl py-8">
      {progress && (
        <AssessmentProgress progress={progress} secondsRemaining={secondsRemaining} />
      )}

      <div className="mt-6">
        <AnimatePresence mode="wait">
          {phase === "generating" ? (
            <motion.div
              key="skeleton"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
            >
              <QuestionSkeleton />
            </motion.div>
          ) : (
            question && (
              <motion.div
                key={question.id}
                initial={{ opacity: 0, x: 24 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: -24 }}
                transition={{ duration: 0.25 }}
              >
                <Card>
                  <CardHeader>
                    <div className="flex items-center gap-2">
                      <Badge variant="outline">{question.category}</Badge>
                      <Badge variant="secondary">{titleCase(question.difficulty)}</Badge>
                    </div>
                    <h2 className="mt-2 text-xl font-semibold leading-snug">
                      {question.question_text}
                    </h2>
                  </CardHeader>
                  <CardContent>
                    <OptionList
                      options={question.options}
                      selected={selected}
                      onSelect={setSelected}
                      disabled={phase === "submitting"}
                    />
                    <div className="mt-6 flex items-center justify-between">
                      <p className="text-xs text-muted-foreground">
                        Tip: press 1–4 to choose, Enter to continue.
                      </p>
                      <Button onClick={submitAnswer} disabled={selected === null || phase === "submitting"}>
                        {phase === "submitting" ? <Loader2 className="animate-spin" /> : null}
                        {progress &&
                        progress.overall_answered + 1 >= progress.overall_total
                          ? "Finish"
                          : "Continue"}
                        <ArrowRight />
                      </Button>
                    </div>
                  </CardContent>
                </Card>
              </motion.div>
            )
          )}
        </AnimatePresence>
      </div>
    </div>
  );
}
