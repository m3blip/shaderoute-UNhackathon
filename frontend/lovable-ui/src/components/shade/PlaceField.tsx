import { AnimatePresence, motion } from "motion/react";
import { Circle, LocateFixed, Pencil } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Button } from "@/components/ui/button";
import { searchPlaces, type PlaceHit } from "@/lib/places.functions";
import { cn } from "@/lib/utils";
import type { Place } from "@/types/shaderoute";

interface PlaceFieldProps {
  label: string;
  value: Place;
  onChange: (place: Place) => void;
}

export default function PlaceField({ label, value, onChange }: PlaceFieldProps) {
  const [query, setQuery] = useState("");
  const [hits, setHits] = useState<PlaceHit[]>([]);
  const [busy, setBusy] = useState(false);
  const [editing, setEditing] = useState(false);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    if (!editing) return;
    if (query.trim().length < 2) {
      setHits([]);
      return;
    }
    if (timer.current) clearTimeout(timer.current);
    timer.current = setTimeout(() => {
      setBusy(true);
      searchPlaces({ data: { query: query.trim() } })
        .then((result) => setHits(result.places))
        .catch(() => setHits([]))
        .finally(() => setBusy(false));
    }, 320);
    return () => {
      if (timer.current) clearTimeout(timer.current);
    };
  }, [query, editing]);

  const pick = (hit: PlaceHit) => {
    onChange({ name: hit.name, lat: hit.lat, lng: hit.lng });
    setEditing(false);
    setQuery("");
    setHits([]);
  };

  // Free text: keep whatever the person typed, pinned to the closest match we found.
  const useAsTyped = () => {
    const text = query.trim();
    if (!text) return;
    const near = hits[0];
    onChange(near ? { name: text, lat: near.lat, lng: near.lng } : { ...value, name: text });
    setEditing(false);
    setQuery("");
    setHits([]);
  };

  return (
    <div className="relative">
      <div
        className={cn(
          "flex items-center gap-3 rounded-xl border bg-card px-3 py-2.5",
          editing ? "border-primary" : "border-border",
        )}
      >
        <span className="grid size-8 shrink-0 place-items-center rounded-lg bg-secondary text-secondary-foreground">
          {label === "From" ? <Circle className="size-3.5" /> : <LocateFixed className="size-4" />}
        </span>
        <div className="min-w-0 flex-1">
          <p className="text-[9px] font-bold uppercase tracking-wider text-muted-foreground">{label}</p>
          {editing ? (
            <input
              autoFocus
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="Type a place in NYC"
              className="w-full bg-transparent text-[14px] font-bold text-foreground outline-none placeholder:text-muted-foreground"
            />
          ) : (
            <p className="truncate text-[14px] font-bold text-foreground">{value.name}</p>
          )}
        </div>
        <Button
          type="button"
          onClick={() => {
            setEditing((open) => !open);
            setQuery("");
          }}
          variant="secondary"
          size="icon"
          className="shrink-0 rounded-lg text-muted-foreground"
          aria-label={editing ? `Cancel editing ${label}` : `Edit ${label}`}
        >
          {editing ? <span className="text-[10px] font-bold">Cancel</span> : <Pencil className="size-3.5" />}
        </Button>
      </div>

      <AnimatePresence>
        {editing && (busy || hits.length > 0 || query.trim().length > 1) ? (
          <motion.div
            initial={{ opacity: 0, y: -6 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -6 }}
            className="absolute inset-x-0 top-full z-20 mt-1.5 overflow-hidden rounded-xl border border-border bg-card shadow-lift"
          >
            {busy && hits.length === 0 ? (
              <p className="px-3.5 py-2.5 text-[11px] font-bold text-ink/45">Looking around the city</p>
            ) : (
              hits.map((hit) => (
                <button
                  key={`${hit.lat}-${hit.lng}-${hit.name}`}
                  type="button"
                  onClick={() => pick(hit)}
                  className="block w-full px-3.5 py-2.5 text-left transition-colors hover:bg-secondary"
                >
                  <span className="block truncate text-[13px] font-bold text-foreground">{hit.name}</span>
                  {hit.detail ? (
                    <span className="block truncate text-[10px] font-semibold text-ink/45">{hit.detail}</span>
                  ) : null}
                </button>
              ))
            )}
            {query.trim().length > 1 ? (
              <button
                type="button"
                onClick={useAsTyped}
                className="block w-full border-t border-border px-3.5 py-2.5 text-left transition-colors hover:bg-secondary"
              >
                <span className="block truncate text-[13px] font-bold text-foreground">
                  Use “{query.trim()}”
                </span>
                <span className="block text-[10px] font-semibold text-muted-foreground">Keep this wording exactly as entered</span>
              </button>
            ) : null}
          </motion.div>
        ) : null}
      </AnimatePresence>
    </div>
  );
}
