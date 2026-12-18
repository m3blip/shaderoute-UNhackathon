import { createFileRoute } from "@tanstack/react-router";
import { AnimatePresence, motion } from "motion/react";
import { ChevronDown, ChevronLeft, ChevronUp, CloudSun, Leaf, Search, Settings, Star, X } from "lucide-react";
import { Suspense, lazy, useEffect, useState } from "react";
import FavoritesPanel from "@/components/shade/FavoritesPanel";
import PlanPanel from "@/components/shade/PlanPanel";
import RoutePanel from "@/components/shade/RoutePanel";
import type { RouteMarker } from "@/components/shade/RouteMap";
import SettingsPanel from "@/components/shade/SettingsPanel";
import SplashScreen from "@/components/shade/SplashScreen";
import { WEATHER_PRESETS } from "@/lib/mockRouteEngine";
import { getOdPairs, getRoute } from "@/lib/shadeApi";
import { cn } from "@/lib/utils";
import type { DetourTolerance, FilterKey, OdPair, RouteResponse } from "@/types/shaderoute";

const RouteMap = lazy(() => import("@/components/shade/RouteMap"));
const springy = { type: "spring" as const, stiffness: 340, damping: 30 };
type AppTab = "search" | "favorites" | "settings";

export const Route = createFileRoute("/")({
  head: () => ({
    meta: [
      { title: "ShadeRoute: climate-aware walking routes in NYC" },
      { name: "description", content: "Find cooler, cleaner walking routes across New York City." },
      { property: "og:title", content: "ShadeRoute: climate-aware walking routes in NYC" },
      { property: "og:description", content: "Find cooler, cleaner walking routes across New York City." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: Home,
});

const INITIAL_PAIR: OdPair = {
  id: "penn_station_to_grand_central",
  label: "Penn Station to Grand Central",
  origin: { name: "Penn Station", lat: 40.749949, lng: -73.994216 },
  destination: { name: "Grand Central Terminal", lat: 40.752236, lng: -73.976193 },
};

function Home() {
  const [pairs, setPairs] = useState<OdPair[]>([]);
  const [pair, setPair] = useState<OdPair>(INITIAL_PAIR);
  const [filters, setFilters] = useState<FilterKey[]>(["shade", "clean_air"]);
  const [budget, setBudget] = useState<DetourTolerance>("some");
  const [response, setResponse] = useState<RouteResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [selectedId, setSelectedId] = useState("");
  const [marker, setMarker] = useState<RouteMarker | null>(null);
  const [tab, setTab] = useState<AppTab>("search");
  const [searchView, setSearchView] = useState<"plan" | "route">("plan");
  const [open, setOpen] = useState(true);
  const [mapReady, setMapReady] = useState(false);
  const [showSplash, setShowSplash] = useState(true);

  useEffect(() => setMapReady(true), []);
  useEffect(() => {
    getOdPairs().then(setPairs).catch(() => setPairs([]));
  }, []);

  // Temporary conditions until the weather endpoint is connected. The interface
  // never asks the user to provide weather and this request shape stays backend-ready.
  const conditions = WEATHER_PRESETS[0];

  useEffect(() => {
    let live = true;
    setLoading(true);
    getRoute({
      od_pair_id: pair.id,
      od_pair: pair,
      departure_time: conditions.departure_time,
      profile: { filters, detour_tolerance: budget, pace_mps: 1.33 },
      conditions: conditions.conditions,
    })
      .then((next) => {
        if (!live) return;
        setResponse(next);
        setSelectedId(next.recommendation.recommended_path_id);
        setMarker(null);
      })
      .finally(() => live && setLoading(false));
    return () => {
      live = false;
    };
  }, [pair, filters, budget]);

  const toggleFilter = (key: FilterKey) =>
    setFilters((current) => (current.includes(key) ? current.filter((item) => item !== key) : [...current, key]));

  const selected = response?.candidates.find((candidate) => candidate.id === selectedId) ?? response?.candidates[0];
  const selectFavorite = (next: OdPair) => {
    setPair(next);
    setTab("search");
    setSearchView("route");
    setOpen(true);
  };

  return (
    <div className="grid min-h-dvh place-items-center bg-frame md:p-6">
      <main className="phone-frame relative h-dvh w-full overflow-hidden bg-background md:h-[844px] md:w-[390px] md:rounded-[44px] md:border-[8px] md:border-foreground">
        <div className="absolute inset-0">
          {mapReady && response ? (
            <Suspense fallback={<div className="h-full w-full bg-muted" />}>
              <RouteMap
                response={response}
                selectedId={selected?.id ?? ""}
                activeMarkerId={marker?.id ?? null}
                bottomPad={open ? 600 : 180}
                onSelectCandidate={(id) => {
                  setSelectedId(id);
                  setTab("search");
                  setSearchView("route");
                  setOpen(true);
                }}
                onPickMarker={setMarker}
              />
            </Suspense>
          ) : (
            <div className="h-full w-full animate-pulse bg-muted" />
          )}
        </div>

        <header className="pointer-events-none absolute inset-x-0 top-0 z-[500] flex items-start justify-between gap-2 p-3 pt-[max(12px,env(safe-area-inset-top))]">
          <motion.div initial={{ opacity: 0, y: -10 }} animate={{ opacity: 1, y: 0 }} className="pointer-events-auto flex items-center gap-2 rounded-xl bg-card/95 px-3 py-2 shadow-soft backdrop-blur">
            <span className="grid size-7 place-items-center rounded-lg bg-primary text-primary-foreground"><Leaf className="size-4" /></span>
            <span className="text-[15px] font-extrabold text-foreground">ShadeRoute</span>
          </motion.div>
          <div className="pointer-events-auto flex items-center gap-2 rounded-xl bg-card/95 px-3 py-2 shadow-soft backdrop-blur">
            <CloudSun className="size-4 text-primary" />
            <div className="leading-none">
              <p className="text-[12px] font-extrabold text-foreground">{conditions.conditions.temp_f}°F</p>
              <p className="mt-1 text-[8px] font-bold uppercase tracking-wider text-muted-foreground">Live conditions</p>
            </div>
          </div>
        </header>

        <AnimatePresence>
          {loading ? (
            <motion.div initial={{ opacity: 0, y: -8 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }} className="absolute left-1/2 top-[70px] z-[500] -translate-x-1/2 rounded-full bg-foreground px-3.5 py-1.5 text-[10px] font-bold text-background shadow-soft">
              Updating your route
            </motion.div>
          ) : null}
        </AnimatePresence>

        <AnimatePresence>
          {marker ? (
            <motion.div initial={{ opacity: 0, y: 18 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: 18 }} transition={springy} className="absolute inset-x-3 z-[600] rounded-xl border border-border bg-card/97 p-3 shadow-lift" style={{ bottom: open ? "calc(72% + 12px)" : "164px" }}>
              <div className="flex items-start gap-3">
                <span className="text-2xl leading-none">{marker.emoji}</span>
                <div className="min-w-0 flex-1">
                  <p className="text-[9px] font-bold uppercase tracking-wider text-primary">{marker.kind}</p>
                  <p className="truncate text-[13px] font-bold text-foreground">{marker.segment.name}</p>
                  <p className="mt-1 text-[10px] font-semibold text-muted-foreground">
                    {Math.round(marker.segment.shade_fraction * 100)}% shade · {marker.segment.traffic_level} traffic · {marker.segment.sun_exposure_min} min sun
                  </p>
                </div>
                <button type="button" onClick={() => setMarker(null)} className="grid size-8 place-items-center rounded-lg bg-muted text-muted-foreground" aria-label="Close map detail"><X className="size-4" /></button>
              </div>
            </motion.div>
          ) : null}
        </AnimatePresence>

        <motion.section layout transition={springy} className="absolute inset-x-0 bottom-0 z-[550] flex flex-col overflow-hidden rounded-t-2xl bg-background/97 shadow-lift backdrop-blur-xl" style={{ height: open ? "72%" : "146px" }}>
          <button type="button" onClick={() => setOpen((value) => !value)} className="mx-auto mt-2 grid h-6 w-12 place-items-center text-muted-foreground" aria-label={open ? "Collapse panel" : "Expand panel"}>
            {open ? <ChevronDown className="size-4" /> : <ChevronUp className="size-4" />}
          </button>

          {open ? (
            <div className="min-h-0 flex-1 overflow-y-auto px-4 pb-24 pt-1">
              <AnimatePresence mode="wait">
                {tab === "search" && searchView === "plan" ? (
                  <PlanPanel key="plan" pair={pair} onPair={setPair} filters={filters} onToggleFilter={toggleFilter} budget={budget} onBudget={setBudget} onViewRoute={() => setSearchView("route")} />
                ) : tab === "search" && response ? (
                  <div key="route">
                    <button type="button" onClick={() => setSearchView("plan")} className="mb-3 flex items-center gap-1 text-[11px] font-bold text-primary"><ChevronLeft className="size-4" /> Edit search</button>
                    <RoutePanel response={response} selectedId={selected?.id ?? ""} onSelect={setSelectedId} />
                  </div>
                ) : tab === "favorites" ? (
                  <FavoritesPanel key="favorites" pairs={pairs} onSelect={selectFavorite} />
                ) : (
                  <SettingsPanel key="settings" />
                )}
              </AnimatePresence>
            </div>
          ) : selected ? (
            <div className="px-4 pt-1">
              <p className="truncate text-[13px] font-bold text-foreground">{selected.label}</p>
              <p className="mt-0.5 text-[10px] font-semibold text-muted-foreground">{selected.total_time_min} min · {selected.minutes_in_sun} min in sun</p>
            </div>
          ) : null}

          <nav className="absolute inset-x-0 bottom-0 grid h-[72px] grid-cols-3 border-t border-border bg-card pb-[max(6px,env(safe-area-inset-bottom))]" aria-label="Main navigation">
            {[
              { id: "search" as const, label: "Search", icon: Search },
              { id: "favorites" as const, label: "Favorites", icon: Star },
              { id: "settings" as const, label: "Settings", icon: Settings },
            ].map((item) => (
              <button key={item.id} type="button" onClick={() => { setTab(item.id); setOpen(true); }} className={cn("relative flex flex-col items-center justify-center gap-1 text-[10px] font-bold transition-colors", tab === item.id ? "text-primary" : "text-muted-foreground")}>
                {tab === item.id ? <motion.span layoutId="nav-indicator" className="absolute top-0 h-0.5 w-8 rounded-full bg-primary" /> : null}
                <item.icon className={cn("size-5", tab === item.id && "stroke-[2.5]")} />
                <span>{item.label}</span>
              </button>
            ))}
          </nav>
        </motion.section>

        <AnimatePresence>
          {showSplash ? <SplashScreen key="splash" onDone={() => setShowSplash(false)} /> : null}
        </AnimatePresence>
      </main>
    </div>
  );
}