import { motion } from "motion/react";
import type { ReactNode } from "react";
import { cn } from "@/lib/utils";
import type { ThermalLabel } from "@/types/shaderoute";

const springy = { type: "spring" as const, stiffness: 420, damping: 24 };

export function Chip({
  active,
  icon,
  label,
  sub,
  onClick,
  className,
}: {
  active: boolean;
  icon?: ReactNode;
  label: string;
  sub?: string;
  onClick: () => void;
  className?: string;
}) {
  return (
    <motion.button
      type="button"
      onClick={onClick}
      whileTap={{ scale: 0.93 }}
      transition={springy}
      aria-pressed={active}
      className={cn(
        "relative flex min-w-0 items-center gap-2 rounded-2xl px-3 py-2.5 text-left transition-colors duration-200",
        "border-2",
        active
          ? "border-happy bg-happy/12 text-ink shadow-[0_8px_20px_-10px_var(--happy)]"
          : "border-border/70 bg-card/80 text-ink/55",
        className,
      )}
    >
      {icon ? <span className={cn("grid size-5 shrink-0 place-items-center transition-transform", active && "scale-110")}>{icon}</span> : null}
      <span className="min-w-0">
        <span className="block truncate font-display text-[13px] font-bold leading-tight">{label}</span>
        {sub ? <span className="block truncate text-[10px] font-semibold opacity-60">{sub}</span> : null}
      </span>
      {active ? (
        <motion.span
          layout
          className="absolute right-2 top-2 h-1.5 w-1.5 rounded-full bg-happy"
          transition={springy}
        />
      ) : null}
    </motion.button>
  );
}

export function Pill({ children, tone = "cool" }: { children: ReactNode; tone?: "cool" | "sun" | "warm" | "sky" }) {
  const tones = {
    cool: "bg-happy/15 text-happy-deep",
    sun: "bg-sun/25 text-ink",
    warm: "bg-coral/18 text-coral-deep",
    sky: "bg-sky/18 text-sky-deep",
  } as const;
  return (
    <span className={cn("rounded-full px-2.5 py-1 font-display text-[11px] font-extrabold", tones[tone])}>
      {children}
    </span>
  );
}

const FACES: Record<ThermalLabel, { tone: string; dot: string }> = {
  Low: { tone: "text-happy-deep", dot: "bg-happy" },
  Moderate: { tone: "text-sky-deep", dot: "bg-sky" },
  High: { tone: "text-coral-deep", dot: "bg-coral" },
  Extreme: { tone: "text-coral-deep", dot: "bg-coral-deep" },
};

export function StressFace({ label, size = "md" }: { label: ThermalLabel; size?: "sm" | "md" }) {
  const item = FACES[label];
  return (
    <span className={cn("inline-flex items-center gap-1 font-display font-extrabold", item.tone)}>
      <span className={cn("rounded-full", item.dot, size === "md" ? "size-2.5" : "size-2")} />
      <span className={size === "md" ? "text-[13px]" : "text-[11px]"}>{label}</span>
    </span>
  );
}

export function StatTile({
  icon,
  value,
  caption,
  children,
}: {
  icon?: ReactNode;
  value?: string;
  caption: string;
  children?: ReactNode;
}) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 10, scale: 0.96 }}
      animate={{ opacity: 1, y: 0, scale: 1 }}
      transition={springy}
      className="rounded-2xl border border-border/60 bg-card/90 px-3 py-2.5 shadow-soft"
    >
      <div className="flex items-baseline gap-1.5">
        {icon ? <span className="text-muted-foreground">{icon}</span> : null}
        {children ?? <span className="font-display text-lg font-extrabold leading-none text-ink">{value}</span>}
      </div>
      <p className="mt-1 text-[10px] font-bold uppercase tracking-wide text-ink/45">{caption}</p>
    </motion.div>
  );
}

export function SectionLabel({ children }: { children: ReactNode }) {
  return (
    <p className="mb-2 text-[10px] font-bold uppercase tracking-[0.14em] text-muted-foreground">{children}</p>
  );
}
