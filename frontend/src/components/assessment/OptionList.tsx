import { motion } from "framer-motion";

import { cn } from "@/lib/utils";

interface OptionListProps {
  options: string[];
  selected: number | null;
  onSelect: (index: number) => void;
  disabled?: boolean;
}

const LETTERS = ["A", "B", "C", "D"];

/** Accessible single-select option list with keyboard hints (1–4). */
export function OptionList({ options, selected, onSelect, disabled }: OptionListProps) {
  return (
    <div role="radiogroup" aria-label="Answer options" className="space-y-3">
      {options.map((option, index) => {
        const isSelected = selected === index;
        return (
          <motion.button
            key={index}
            type="button"
            role="radio"
            aria-checked={isSelected}
            disabled={disabled}
            onClick={() => onSelect(index)}
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: index * 0.04 }}
            className={cn(
              "group flex w-full items-center gap-4 rounded-lg border p-4 text-left transition-all focus-ring disabled:opacity-60",
              isSelected
                ? "border-primary bg-accent ring-2 ring-primary"
                : "border-border bg-card hover:border-primary/50 hover:bg-accent/40",
            )}
          >
            <span
              className={cn(
                "flex size-8 shrink-0 items-center justify-center rounded-md border text-sm font-semibold transition-colors",
                isSelected
                  ? "border-primary bg-primary text-primary-foreground"
                  : "border-border text-muted-foreground group-hover:border-primary/50",
              )}
            >
              {LETTERS[index]}
            </span>
            <span className="text-sm sm:text-base">{option}</span>
          </motion.button>
        );
      })}
    </div>
  );
}
