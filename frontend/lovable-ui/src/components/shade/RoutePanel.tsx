import { AnimatePresence, motion, useReducedMotion } from "motion/react";
import { BusFront, Clock3, Droplets, Flame, Footprints, Leaf, Snowflake, ThermometerSun, Trees } from "lucide-react";
import { Pill, SectionLabel, StatTile, StressFace } from "@/components/shade/bits";
import { cn } from "@/lib/utils";
import type { RouteResponse } from "@/types/shaderoute";

const springy = { type: "spring" as const, stiffness: 380, damping: 26 };

function routeAdvantages(candidate: RouteResponse["candidates"][number]) {
  const totalWalkingTime = candidate.segments.reduce((sum, segment) => sum + segment.walk_time_min, 0);
  const shadedWalkingTime = candidate.segments.reduce(
    (sum, segment) => sum + segment.walk_time_min * segment.shade_fraction,
    0,
  );
  const shadeCoverage = totalWalkingTime > 0 ? Math.round((shadedWalkingTime / totalWalkingTime) * 100) : 0;
  const waterStops = candidate.segments.filter((segment) => segment.water_fountain).length;
  const shadedStops = candidate.segments.filter(
    (segment) => segment.bus_stop_shelter && segment.shelter_has_shade,
  ).length;
  const coolingStops = candidate.segments.filter((segment) => segment.cooling_center).length;
  const treeSections = candidate.segments.filter((segment) => segment.trees > 0).length;

  return [
    {
      key: "shade",
      icon: Leaf,
      title: `${shadeCoverage}% shade coverage`,
      detail: shadeCoverage >= 70 ? "Most of this walk stays out of direct sun" : "Shade is included where the route can find it",
    },
    ...(waterStops > 0
      ? [{ key: "water", icon: Droplets, title: `${waterStops} water ${waterStops === 1 ? "stop" : "stops"}`, detail: "A fountain is available along the way" }]
      : []),
    ...(shadedStops > 0
      ? [{ key: "transit", icon: BusFront, title: `${shadedStops} shaded bus ${shadedStops === 1 ? "stop" : "stops"}`, detail: "Covered places to pause are on this route" }]
      : []),
    ...(coolingStops > 0
      ? [{ key: "cooling", icon: Snowflake, title: `${coolingStops} cooling ${coolingStops === 1 ? "location" : "locations"}`, detail: "Indoor cooling is nearby if you need a break" }]
      : []),
    ...(treeSections > 0
      ? [{ key: "trees", icon: Trees, title: `${treeSections} tree-lined ${treeSections === 1 ? "section" : "sections"}`, detail: `${candidate.trees_total} trees contribute shade along the walk` }]
      : []),
  ];
}

export interface RoutePanelProps {
  response: RouteResponse;
  selectedId: string;
  onSelect: (id: string) => void;
}

export default function RoutePanel({ response, selectedId, onSelect }: RoutePanelProps) {
  const reduceMotion = useReducedMotion();
  const { candidates, recommendation, conditions } = response;
  const selected = candidates.find((c) => c.id === selectedId) ?? candidates[0];
  if (!selected) return null;
  const winnerId = recommendation.recommended_path_id;
  const alternatives = candidates.filter((c) => c.id !== selected.id);
  const isWinner = selected.id === winnerId;
  const advantages = routeAdvantages(selected);

  return (
    <motion.div
      initial={{ opacity: 0, y: 14 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, y: -10 }}
      transition={springy}
      className="space-y-4 pb-2"
    >
      <AnimatePresence mode="wait">
        <motion.section
          key={selected.id}
          initial={{ opacity: 0, scale: 0.97, y: 12 }}
          animate={{ opacity: 1, scale: 1, y: 0 }}
          exit={{ opacity: 0, scale: 0.97, y: -10 }}
          transition={springy}
          className={cn(
            "relative overflow-hidden rounded-xl border p-4",
            isWinner
              ? "border-primary/40 bg-card shadow-soft"
              : "border-border bg-card shadow-soft",
          )}
        >
          {isWinner ? (
            <motion.span
              className="absolute right-3 top-3 rounded-full bg-primary px-2.5 py-1 text-[9px] font-bold uppercase tracking-wide text-primary-foreground"
            >
              Recommended
            </motion.span>
          ) : null}

          <h2 className="pr-24 font-display text-[19px] font-extrabold leading-tight text-ink">{selected.label}</h2>
          <p className="mt-1 text-[12px] font-semibold text-ink/55">{selected.description}</p>

          <p className="mt-3 rounded-2xl bg-card/75 p-3 text-[13px] font-semibold leading-snug text-ink/80">
            {isWinner ? recommendation.summary : recommendation.per_path_notes[selected.id]}
          </p>

          <div className="mt-3 flex flex-wrap gap-1.5">
            {(isWinner ? recommendation.tradeoffs : [`${selected.total_time_min} min`, `${selected.minutes_in_sun} min sun`]).map(
              (item, index) => (
                <motion.span
                  key={item}
                  initial={{ opacity: 0, scale: 0.8 }}
                  animate={{ opacity: 1, scale: 1 }}
                  transition={{ ...springy, delay: 0.05 * index }}
                >
                  <Pill tone={index % 3 === 0 ? "cool" : index % 3 === 1 ? "sun" : "sky"}>{item}</Pill>
                </motion.span>
              ),
            )}
          </div>

          <div className="mt-4 border-t border-border/70 pt-4">
            <SectionLabel>Route advantages</SectionLabel>
            <div className="flex flex-wrap gap-1.5">
              {advantages.map((advantage, index) => {
                const Icon = advantage.icon;
                return (
                  <motion.span
                    key={`${selected.id}-${advantage.key}`}
                    title={advantage.detail}
                    initial={reduceMotion ? false : { opacity: 0, scale: 0.85 }}
                    animate={{ opacity: 1, scale: 1 }}
                    transition={reduceMotion ? { duration: 0 } : { ...springy, delay: 0.08 + index * 0.06 }}
                    className="inline-flex items-center gap-1.5 rounded-full border border-primary/15 bg-primary/8 py-1.5 pr-3 pl-2"
                  >
                    <motion.span
                      className="grid size-5 shrink-0 place-items-center rounded-full bg-primary/15 text-primary"
                      {...(reduceMotion
                        ? {}
                        : {
                            animate: { scale: [1, 1.18, 1] },
                            transition: { duration: 2.4, repeat: Infinity, ease: "easeInOut" as const, delay: index * 0.4 },
                          })}
                    >
                      <Icon className="size-3" aria-hidden="true" />
                    </motion.span>
                    <span className="text-[11px] font-extrabold leading-none text-ink">{advantage.title}</span>
                  </motion.span>
                );
              })}
            </div>
          </div>

          <div className="mt-3 grid grid-cols-2 gap-2">
            <StatTile icon={<Footprints className="size-4" />} value={`${selected.total_time_min} min`} caption="Total walking" />
            <StatTile icon={<Clock3 className="size-4" />} value={`${selected.minutes_in_sun} min`} caption="Direct sun" />
            <StatTile icon={<Flame className="size-4" />} value={`${selected.longest_sun_stretch_min} min`} caption="Longest sun stretch" />
            <StatTile icon={<ThermometerSun className="size-4" />} caption={`Feels like ${selected.thermal_stress.estimated_feels_like_f}°F`}>
              <StressFace label={selected.thermal_stress.label} />
            </StatTile>
          </div>
        </motion.section>
      </AnimatePresence>

      <section>
        <SectionLabel>Alternative routes ({alternatives.length})</SectionLabel>
        <div className="space-y-2">
          {alternatives.map((candidate) => (
            <motion.button
              key={candidate.id}
              type="button"
              layout
              whileTap={{ scale: 0.98 }}
              onClick={() => onSelect(candidate.id)}
              className="flex w-full items-center gap-3 rounded-xl border border-border bg-card px-3.5 py-3 text-left"
            >
              <span className="min-w-0 flex-1">
                <span className="block truncate font-display text-[13px] font-extrabold text-ink">
                  {candidate.label}
                  {candidate.id === winnerId ? " · Recommended" : ""}
                </span>
                <span className="mt-0.5 flex gap-2 text-[11px] font-bold text-ink/50">
                  <span>{candidate.total_time_min} min</span>
                  <span>{candidate.minutes_in_sun} min sun</span>
                  <span>Air score {candidate.pollution_dose}</span>
                </span>
              </span>
              <StressFace label={candidate.thermal_stress.label} size="sm" />
            </motion.button>
          ))}
        </div>
      </section>

      <section className="rounded-xl bg-muted p-3.5">
        <SectionLabel>Why this route</SectionLabel>
        <p className="text-[12px] font-semibold leading-snug text-ink/65">
          Fastest possible walk is {response.fastest_time_min} min, and you allowed up to {response.time_budget_min} min.
          Current conditions favor {recommendation.source.replace("mock proxy model, weighting ", "")}
          {conditions.wildfire_smoke_day ? ", with air quality weighted more heavily." : "."}
        </p>
      </section>

      <p className="px-1 text-[10px] font-semibold leading-relaxed text-ink/35">
        Shade, air quality, and heat exposure are modeled estimates. Conditions may vary by block. Not medical advice.
      </p>
    </motion.div>
  );
}
