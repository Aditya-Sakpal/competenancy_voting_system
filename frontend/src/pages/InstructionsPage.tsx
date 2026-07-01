import { motion } from "framer-motion";
import {
  AlarmClock,
  ArrowRight,
  CheckCircle2,
  Gauge,
  Keyboard,
  ListChecks,
  Loader2,
  Sparkles,
} from "lucide-react";
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { assessmentApi, apiErrorMessage } from "@/lib/api";

const POINTS = [
  {
    icon: ListChecks,
    title: "Three sections, 15 questions",
    body: "Civic Knowledge, Policy Reasoning, and Critical Thinking — five questions each.",
  },
  {
    icon: Gauge,
    title: "Adaptive difficulty",
    body: "Everyone starts at Medium. Answer correctly and questions get harder; miss one and they ease off.",
  },
  {
    icon: AlarmClock,
    title: "3 minutes per section",
    body: "Each section has its own 3-minute timer. When it runs out, you move to the next section and are scored on what you completed.",
  },
  {
    icon: Sparkles,
    title: "Generated live by Claude",
    body: "Questions are written on demand, kept neutral and non-partisan, and never repeated within an attempt.",
  },
  {
    icon: CheckCircle2,
    title: "Learn afterward",
    body: "You'll see your score, a breakdown by section, and an explanation for every question.",
  },
  {
    icon: Keyboard,
    title: "Keyboard friendly",
    body: "Press 1–4 to choose an option and Enter to continue. Press T to toggle the theme.",
  },
];

export function InstructionsPage() {
  const navigate = useNavigate();
  const [starting, setStarting] = useState(false);

  async function handleStart() {
    setStarting(true);
    try {
      await assessmentApi.start();
      navigate("/assessment");
    } catch (error) {
      toast.error(apiErrorMessage(error, "Could not start the assessment."));
      setStarting(false);
    }
  }

  return (
    <div className="container max-w-3xl py-12">
      <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }}>
        <h1 className="text-3xl font-bold tracking-tight">Before you begin</h1>
        <p className="mt-2 text-muted-foreground">
          A quick overview of how the assessment works.
        </p>
      </motion.div>

      <div className="mt-8 space-y-3">
        {POINTS.map((point, index) => (
          <motion.div
            key={point.title}
            initial={{ opacity: 0, x: -12 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: index * 0.06 }}
          >
            <Card>
              <CardHeader className="flex-row items-start gap-4 space-y-0">
                <span className="flex size-10 shrink-0 items-center justify-center rounded-lg bg-accent text-accent-foreground">
                  <point.icon className="size-5" />
                </span>
                <div>
                  <CardTitle className="text-base">{point.title}</CardTitle>
                  <CardContent className="p-0 pt-1 text-sm text-muted-foreground">
                    {point.body}
                  </CardContent>
                </div>
              </CardHeader>
            </Card>
          </motion.div>
        ))}
      </div>

      <div className="mt-8 flex justify-end">
        <Button size="lg" onClick={handleStart} disabled={starting}>
          {starting ? <Loader2 className="animate-spin" /> : null}
          Begin assessment <ArrowRight />
        </Button>
      </div>
    </div>
  );
}
