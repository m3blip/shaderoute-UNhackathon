import { ArrowRight, MessageSquareText } from "lucide-react";
import { motion } from "motion/react";
import { useState } from "react";
import VoiceButton from "@/components/shade/VoiceButton";
import { searchPlaces } from "@/lib/places.functions";
import type { OdPair } from "@/types/shaderoute";

interface TripPromptProps {
  onPair: (pair: OdPair) => void;
}

function splitTrip(text: string) {
  const cleaned = text.trim().replace(/[?.!]+$/, "");
  const match = cleaned.match(/(?:go|walk|travel|get)?\s*from\s+(.+?)\s+to\s+(.+)/i);
  const from = match?.[1]?.trim();
  const to = match?.[2]?.trim();
  return from && to ? { from, to } : null;
}

export default function TripPrompt({ onPair }: TripPromptProps) {
  const [value, setValue] = useState("");
  const [status, setStatus] = useState("");
  const [busy, setBusy] = useState(false);

  const submit = async () => {
    const trip = splitTrip(value);
    if (!trip) {
      setStatus('Try “I want to go from Bryant Park to Grand Central.”');
      return;
    }
    setBusy(true);
    setStatus("Finding both places…");
    try {
      const [from, to] = await Promise.all([
        searchPlaces({ data: { query: trip.from } }),
        searchPlaces({ data: { query: trip.to } }),
      ]);
      const origin = from.places[0];
      const destination = to.places[0];
      if (!origin || !destination) {
        setStatus("I could not match both places. Try adding a neighborhood or street.");
        return;
      }
      onPair({
        id: "natural_language_trip",
        label: `${origin.name} to ${destination.name}`,
        origin: { name: origin.name, lat: origin.lat, lng: origin.lng },
        destination: { name: destination.name, lat: destination.lat, lng: destination.lng },
      });
      setStatus("Route updated");
    } catch {
      setStatus("Search is unavailable right now. Please try again.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="rounded-xl border border-border bg-card p-3 shadow-soft">
      <div className="mb-2 flex items-center gap-2">
        <MessageSquareText className="size-4 text-primary" aria-hidden="true" />
        <div>
          <h3 className="text-[13px] font-bold text-foreground">Describe your trip</h3>
          <p className="text-[10px] font-medium text-muted-foreground">Enter a full trip request or use voice input.</p>
        </div>
      </div>
      <div className="flex items-end gap-2 rounded-lg bg-muted p-2 pl-3">
        <textarea
          value={value}
          onChange={(event) => {
            setValue(event.target.value);
            setStatus("");
          }}
          rows={2}
          placeholder="I want to go from SoHo to Union Square"
          className="min-h-11 flex-1 resize-none bg-transparent text-[13px] font-semibold leading-snug text-foreground outline-none placeholder:text-muted-foreground"
          aria-label="Describe where you want to go"
        />
        <VoiceButton onText={(text) => setValue(text)} title="Describe your trip by voice" />
        <motion.button
          type="button"
          whileTap={{ scale: 0.94 }}
          onClick={submit}
          disabled={busy || !value.trim()}
          className="grid size-10 shrink-0 place-items-center rounded-lg bg-primary text-primary-foreground disabled:opacity-40"
          aria-label="Search this trip"
        >
          <ArrowRight className="size-4" />
        </motion.button>
      </div>
      {status ? <p className="mt-2 text-[10px] font-semibold text-muted-foreground">{status}</p> : null}
    </section>
  );
}