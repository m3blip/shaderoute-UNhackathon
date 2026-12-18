import { motion, useReducedMotion } from "motion/react";
import { Footprints } from "lucide-react";
import { useEffect } from "react";

type Props = { onDone: () => void; duration?: number };

/** Story splash: a walk from A to B past trees, shade and water. */
export default function SplashScreen({ onDone, duration = 3600 }: Props) {
  const reduced = useReducedMotion();

  useEffect(() => {
    const timer = window.setTimeout(onDone, reduced ? 900 : duration);
    return () => window.clearTimeout(timer);
  }, [onDone, duration, reduced]);

  const walk = reduced ? { duration: 0.01 } : { duration: 2.3, delay: 0.5, ease: "easeInOut" as const };

  return (
    <motion.div
      initial={{ opacity: 1 }}
      exit={{ opacity: 0, scale: 1.05 }}
      transition={{ duration: 0.5, ease: "easeOut" }}
      className="absolute inset-0 z-[900] flex flex-col items-center justify-center overflow-hidden"
      style={{
        background:
          "linear-gradient(175deg, var(--sky) 0%, color-mix(in oklab, var(--sun) 55%, var(--cream)) 42%, var(--cream) 68%, color-mix(in oklab, var(--happy) 32%, var(--cream)) 100%)",
      }}
    >
      {/* sun */}
      <motion.div
        aria-hidden
        className="absolute right-8 top-14 size-20 rounded-full"
        style={{ background: "var(--sun)", boxShadow: "0 0 70px 30px color-mix(in oklab, var(--sun) 45%, transparent)" }}
        initial={{ scale: 0.5, opacity: 0, y: 26 }}
        animate={{ scale: 1, opacity: 1, y: 0 }}
        transition={{ duration: 1.1, ease: "easeOut" }}
      />

      {/* story scene */}
      <div className="relative mt-10 h-[210px] w-[320px]">
        <svg viewBox="0 0 320 210" className="absolute inset-0 h-full w-full" aria-hidden>
          {/* water */}
          <motion.path
            d="M0 168 Q80 156 160 168 T320 168 L320 210 L0 210 Z"
            fill="color-mix(in oklab, var(--sky) 62%, var(--cream))"
            initial={{ opacity: 0, y: 24 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.9, delay: 0.25 }}
          />
          {[40, 130, 220].map((x, i) => (
            <motion.path
              key={x}
              d={`M${x} 186 q10 -6 20 0 q10 6 20 0`}
              stroke="color-mix(in oklab, var(--cream) 75%, transparent)"
              strokeWidth="3"
              fill="none"
              strokeLinecap="round"
              initial={{ opacity: 0 }}
              animate={reduced ? { opacity: 0.9 } : { opacity: [0.3, 0.95, 0.3], x: [0, 8, 0] }}
              transition={reduced ? { duration: 0.2 } : { duration: 3, repeat: Infinity, delay: i * 0.4 }}
            />
          ))}

          {/* path */}
          <motion.path
            id="walkline"
            d="M24 150 C 90 118, 120 176, 176 132 S 250 104, 296 118"
            stroke="var(--happy-deep)"
            strokeWidth="5"
            strokeLinecap="round"
            strokeDasharray="1 11"
            fill="none"
            initial={{ pathLength: 0, opacity: 0 }}
            animate={{ pathLength: 1, opacity: 1 }}
            transition={{ duration: reduced ? 0.2 : 1.6, delay: 0.35, ease: "easeInOut" }}
          />

          {/* trees + shade pools */}
          {[
            { x: 70, y: 126, s: 1 },
            { x: 150, y: 104, s: 0.82 },
            { x: 232, y: 112, s: 1.08 },
          ].map((t, i) => (
            <motion.g
              key={t.x}
              initial={{ opacity: 0, y: 16, scale: 0.7 }}
              animate={{ opacity: 1, y: 0, scale: 1 }}
              transition={{ type: "spring", stiffness: 240, damping: 16, delay: 0.5 + i * 0.18 }}
              style={{ transformOrigin: `${t.x}px ${t.y + 40}px` }}
            >
              <ellipse cx={t.x + 6} cy={t.y + 46} rx={26 * t.s} ry={6} fill="color-mix(in oklab, var(--happy-deep) 22%, transparent)" />
              <rect x={t.x + 2} y={t.y + 18} width="7" height="28" rx="3" fill="color-mix(in oklab, var(--happy-deep) 70%, var(--ink))" />
              <circle cx={t.x + 5} cy={t.y + 12} r={20 * t.s} fill="var(--happy)" />
              <circle cx={t.x - 8} cy={t.y + 22} r={13 * t.s} fill="var(--happy-deep)" opacity="0.85" />
              <circle cx={t.x + 20} cy={t.y + 22} r={12 * t.s} fill="var(--happy-deep)" opacity="0.7" />
            </motion.g>
          ))}

          {/* start and end pins */}
          <motion.circle cx="24" cy="150" r="7" fill="var(--ink)" stroke="var(--cream)" strokeWidth="3" initial={{ scale: 0 }} animate={{ scale: 1 }} transition={{ type: "spring", stiffness: 300, damping: 15, delay: 0.3 }} style={{ transformOrigin: "24px 150px" }} />
          <motion.circle cx="296" cy="118" r="7" fill="var(--coral-deep)" stroke="var(--cream)" strokeWidth="3" initial={{ scale: 0 }} animate={{ scale: 1 }} transition={{ type: "spring", stiffness: 300, damping: 15, delay: 1.9 }} style={{ transformOrigin: "296px 118px" }} />
        </svg>

        {/* walker travelling the path */}
        <motion.div
          className="absolute left-0 top-0 grid size-8 place-items-center rounded-full border-2 border-[var(--cream)] bg-[var(--card)] text-[var(--happy-deep)] shadow-lift"
          style={{ offsetPath: "path('M24 150 C 90 118, 120 176, 176 132 S 250 104, 296 118')", offsetDistance: "0%", offsetRotate: "0deg" } as never}
          initial={{ offsetDistance: "0%", opacity: 0 } as never}
          animate={{ offsetDistance: "100%", opacity: 1 } as never}
          transition={walk}
        >
          <Footprints className="size-4" />
        </motion.div>
      </div>

      <div className="relative mt-4 flex flex-col items-center">
        <motion.h1
          className="text-[32px] font-extrabold tracking-tight text-[var(--ink)]"
          initial={{ y: 22, opacity: 0 }}
          animate={{ y: 0, opacity: 1 }}
          transition={{ type: "spring", stiffness: 260, damping: 22, delay: 0.15 }}
        >
          ShadeRoute
        </motion.h1>
        <motion.p
          className="mt-1 text-[12px] font-semibold text-[var(--ink)]/70"
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.45, duration: 0.4 }}
        >
          Cooler, cleaner walks across New York City
        </motion.p>
        <motion.div className="mt-4 h-1 w-28 overflow-hidden rounded-full bg-[var(--ink)]/12" initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 0.5 }}>
          <motion.div
            className="h-full w-full origin-left rounded-full bg-[var(--happy-deep)]"
            initial={{ scaleX: 0 }}
            animate={{ scaleX: 1 }}
            transition={{ delay: 0.5, duration: Math.max(0.4, (duration - 800) / 1000), ease: "easeInOut" }}
          />
        </motion.div>
      </div>
    </motion.div>
  );
}
