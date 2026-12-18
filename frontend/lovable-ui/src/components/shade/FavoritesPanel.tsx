import { ArrowUpRight, BriefcaseBusiness, Home, MapPin, Star } from "lucide-react";
import { motion } from "motion/react";
import type { OdPair } from "@/types/shaderoute";

interface FavoritesPanelProps {
  pairs: OdPair[];
  onSelect: (pair: OdPair) => void;
}

const icons = [Home, BriefcaseBusiness, MapPin];

export default function FavoritesPanel({ pairs, onSelect }: FavoritesPanelProps) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, y: -8 }}
      className="space-y-4 pb-4"
    >
      <header className="px-1">
        <p className="text-[11px] font-bold uppercase tracking-[0.14em] text-muted-foreground">Saved routes</p>
        <h2 className="mt-1 text-xl font-bold text-foreground">Your regular walks</h2>
      </header>

      <div className="space-y-2">
        {pairs.map((pair, index) => {
          const Icon = icons[index] ?? MapPin;
          return (
            <motion.button
              key={pair.id}
              type="button"
              whileTap={{ scale: 0.98 }}
              onClick={() => onSelect(pair)}
              className="flex w-full items-center gap-3 rounded-xl border border-border bg-card p-3 text-left shadow-soft"
            >
              <span className="grid size-10 shrink-0 place-items-center rounded-lg bg-secondary text-secondary-foreground">
                <Icon className="size-4" aria-hidden="true" />
              </span>
              <span className="min-w-0 flex-1">
                <span className="block truncate text-[13px] font-bold text-foreground">{pair.origin.name}</span>
                <span className="mt-0.5 block truncate text-[11px] font-medium text-muted-foreground">
                  to {pair.destination.name}
                </span>
              </span>
              <ArrowUpRight className="size-4 text-muted-foreground" aria-hidden="true" />
            </motion.button>
          );
        })}
      </div>

      <div className="flex items-start gap-2 rounded-xl bg-secondary p-3 text-secondary-foreground">
        <Star className="mt-0.5 size-4 shrink-0" aria-hidden="true" />
        <p className="text-[11px] font-semibold leading-relaxed">
          Frequent routes are shown here for quick access. Saved route sync will connect with your account service.
        </p>
      </div>
    </motion.div>
  );
}