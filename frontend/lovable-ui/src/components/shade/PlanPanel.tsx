import { Droplets, Gauge, Leaf, MessageSquareText, Route, ShieldCheck, Timer, Umbrella, Waypoints, Wind } from "lucide-react";
import { motion } from "motion/react";
import { useState } from "react";
import PlaceField from "@/components/shade/PlaceField";
import TripPrompt from "@/components/shade/TripPrompt";
import { Chip, SectionLabel } from "@/components/shade/bits";
import { Button } from "@/components/ui/button";
import { BUDGETS } from "@/lib/mockRouteEngine";
import type { DetourTolerance, FilterKey, OdPair, Place } from "@/types/shaderoute";

const FILTERS = [
  { key: "shade" as const, icon: Umbrella, label: "More shade", sub: "Reduce direct sun" },
  { key: "clean_air" as const, icon: Wind, label: "Cleaner air", sub: "Avoid heavy traffic" },
  { key: "speed" as const, icon: Timer, label: "Fastest route", sub: "Minimize walking time" },
  { key: "cooling" as const, icon: ShieldCheck, label: "Cooling stops", sub: "Indoor relief nearby" },
  { key: "water" as const, icon: Droplets, label: "Water access", sub: "Fountains along the way" },
  { key: "shaded_transit" as const, icon: Leaf, label: "Covered stops", sub: "Sheltered waiting areas" },
];

export interface PlanPanelProps {
  pair: OdPair;
  onPair: (pair: OdPair) => void;
  filters: FilterKey[];
  onToggleFilter: (key: FilterKey) => void;
  budget: DetourTolerance;
  onBudget: (id: DetourTolerance) => void;
  onViewRoute: () => void;
}

export default function PlanPanel({ pair, onPair, filters, onToggleFilter, budget, onBudget, onViewRoute }: PlanPanelProps) {
  const [entryMode, setEntryMode] = useState<"places" | "prompt">("places");
  const setPlace = (which: "origin" | "destination", place: Place) => {
    const next = which === "origin" ? { ...pair, origin: place } : { ...pair, destination: place };
    onPair({ ...next, id: "custom_trip", label: `${next.origin.name} to ${next.destination.name}` });
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, y: -8 }}
      className="space-y-5 pb-4"
    >
      <header className="px-1">
        <p className="text-[11px] font-bold uppercase tracking-[0.14em] text-muted-foreground">Route planner</p>
        <h2 className="mt-1 text-xl font-bold text-foreground">Where are you headed?</h2>
      </header>

      <section className="space-y-3">
        <div className="grid grid-cols-2 gap-1 rounded-xl bg-muted p-1" aria-label="Search input method">
          <Button
            type="button"
            variant={entryMode === "places" ? "default" : "ghost"}
            onClick={() => setEntryMode("places")}
            className="h-10 rounded-lg text-[12px] shadow-none"
          >
            <Waypoints />
            From &amp; To
          </Button>
          <Button
            type="button"
            variant={entryMode === "prompt" ? "default" : "ghost"}
            onClick={() => setEntryMode("prompt")}
            className="h-10 rounded-lg text-[12px] shadow-none"
          >
            <MessageSquareText />
            Describe trip
          </Button>
        </div>
        {entryMode === "places" ? (
          <motion.div key="places" initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} className="space-y-2">
            <PlaceField label="From" value={pair.origin} onChange={(place) => setPlace("origin", place)} />
            <PlaceField label="To" value={pair.destination} onChange={(place) => setPlace("destination", place)} />
          </motion.div>
        ) : (
          <motion.div key="prompt" initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }}>
            <TripPrompt onPair={onPair} />
          </motion.div>
        )}
      </section>

      <section>
        <SectionLabel>Route priorities</SectionLabel>
        <div className="grid grid-cols-2 gap-2">
          {FILTERS.map((filter) => (
            <Chip
              key={filter.key}
              icon={<filter.icon className="size-4" />}
              label={filter.label}
              sub={filter.sub}
              active={filters.includes(filter.key)}
              onClick={() => onToggleFilter(filter.key)}
            />
          ))}
        </div>
      </section>

      <section>
        <SectionLabel>Extra walking time</SectionLabel>
        <div className="grid grid-cols-3 gap-2">
          {BUDGETS.map((item) => (
            <Chip
              key={item.id}
              icon={item.id === "none" ? <Gauge className="size-4" /> : <Route className="size-4" />}
              label={item.label}
              sub={item.id === "none" ? "Direct" : item.id === "some" ? "Up to 35%" : "Up to 70%"}
              active={item.id === budget}
              onClick={() => onBudget(item.id)}
              className="px-2"
            />
          ))}
        </div>
      </section>

      <Button
        type="button"
        onClick={onViewRoute}
        className="h-12 w-full rounded-xl text-[14px] font-bold shadow-soft"
      >
        View recommended route
      </Button>
    </motion.div>
  );
}