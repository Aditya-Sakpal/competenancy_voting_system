import { motion } from "framer-motion";
import { ArrowRight, Brain, Landmark, Scale, Sparkles } from "lucide-react";
import { useNavigate } from "react-router-dom";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { useAuth } from "@/hooks/useAuth";

const SECTIONS = [
  {
    icon: Landmark,
    title: "Civic Knowledge",
    description:
      "Constitution, rights and duties, the branches of government, elections, taxation, and public finance.",
  },
  {
    icon: Scale,
    title: "Policy Reasoning",
    description:
      "Realistic, non-partisan public-policy scenarios that test sound reasoning about trade-offs.",
  },
  {
    icon: Brain,
    title: "Critical Thinking",
    description:
      "Source evaluation, misinformation detection, statistics, logical fallacies, and fact vs. opinion.",
  },
];

export function LandingPage() {
  const navigate = useNavigate();
  const { isAuthenticated } = useAuth();

  return (
    <div className="container py-16">
      <motion.div
        initial={{ opacity: 0, y: 16 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5 }}
        className="mx-auto max-w-3xl text-center"
      >
        <Badge variant="secondary" className="mb-4 gap-1.5">
          <Sparkles className="size-3.5" /> Powered by Claude · Adaptive difficulty
        </Badge>
        <h1 className="text-balance text-4xl font-bold tracking-tight sm:text-5xl">
          Measure civic and policy understanding
        </h1>
        <p className="mt-4 text-pretty text-lg text-muted-foreground">
          A 15-question adaptive assessment across three sections. Every question is generated on the
          fly, neutral by design, and explained afterward so you learn as you go.
        </p>
        <div className="mt-8 flex flex-wrap items-center justify-center gap-3">
          <Button size="lg" onClick={() => navigate(isAuthenticated ? "/instructions" : "/auth")}>
            Start assessment <ArrowRight />
          </Button>
          <Button size="lg" variant="outline" onClick={() => navigate("/auth")}>
            {isAuthenticated ? "Go to dashboard" : "Sign in"}
          </Button>
        </div>
      </motion.div>

      <div className="mt-16 grid gap-6 md:grid-cols-3">
        {SECTIONS.map((section, index) => (
          <motion.div
            key={section.title}
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.4, delay: 0.1 * index }}
          >
            <Card className="h-full">
              <CardHeader>
                <span className="mb-2 flex size-11 items-center justify-center rounded-lg bg-accent text-accent-foreground">
                  <section.icon className="size-6" />
                </span>
                <CardTitle>{section.title}</CardTitle>
                <CardDescription>5 questions · adaptive</CardDescription>
              </CardHeader>
              <CardContent className="text-sm text-muted-foreground">
                {section.description}
              </CardContent>
            </Card>
          </motion.div>
        ))}
      </div>
    </div>
  );
}
