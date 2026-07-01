import { Info } from "lucide-react";

import { cn } from "@/lib/utils";

/**
 * Persistent banner making the research/educational framing explicit. This is
 * a study prototype — not a tool for real elections or voting-rights decisions.
 */
export function DisclaimerBanner({ className }: { className?: string }) {
  return (
    <div
      role="note"
      className={cn(
        "flex items-start gap-2 border-b border-amber-500/30 bg-amber-500/10 px-4 py-2 text-center text-xs text-amber-700 dark:text-amber-300",
        className,
      )}
    >
      <Info className="mt-0.5 hidden shrink-0 sm:block" />
      <p className="mx-auto max-w-3xl">
        <strong>Research &amp; educational prototype.</strong> This platform studies civic-knowledge
        assessment. It is <strong>not</strong> for use in real elections or for any decision about a
        person&apos;s voting rights.
      </p>
    </div>
  );
}
