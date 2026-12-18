import { Bell, ChevronRight, ShieldCheck, UserRound } from "lucide-react";
import { motion } from "motion/react";
import { useState } from "react";

export default function SettingsPanel() {
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [pace, setPace] = useState("Average");
  const [saved, setSaved] = useState(false);

  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, y: -8 }}
      className="space-y-4 pb-4"
    >
      <header className="px-1">
        <p className="text-[11px] font-bold uppercase tracking-[0.14em] text-muted-foreground">Settings</p>
        <h2 className="mt-1 text-xl font-bold text-foreground">Your walking profile</h2>
      </header>

      <form
        className="space-y-3 rounded-xl border border-border bg-card p-4 shadow-soft"
        onSubmit={(event) => {
          event.preventDefault();
          setSaved(true);
        }}
      >
        <div className="flex items-center gap-2 border-b border-border pb-3">
          <span className="grid size-9 place-items-center rounded-lg bg-secondary text-secondary-foreground">
            <UserRound className="size-4" aria-hidden="true" />
          </span>
          <div>
            <h3 className="text-[13px] font-bold text-foreground">Profile details</h3>
             <p className="text-[10px] font-medium text-muted-foreground">Used to tailor route timing and recommendations.</p>
          </div>
        </div>
        <label className="block">
          <span className="mb-1.5 block text-[10px] font-bold uppercase tracking-wider text-muted-foreground">Name</span>
          <input
            value={name}
            onChange={(event) => setName(event.target.value)}
            placeholder="Your name"
            className="h-11 w-full rounded-lg border border-input bg-background px-3 text-[13px] font-semibold text-foreground outline-none focus:border-primary"
          />
        </label>
        <label className="block">
          <span className="mb-1.5 block text-[10px] font-bold uppercase tracking-wider text-muted-foreground">Email</span>
          <input
            type="email"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            placeholder="you@example.com"
            className="h-11 w-full rounded-lg border border-input bg-background px-3 text-[13px] font-semibold text-foreground outline-none focus:border-primary"
          />
        </label>
        <label className="block">
          <span className="mb-1.5 block text-[10px] font-bold uppercase tracking-wider text-muted-foreground">Walking pace</span>
          <select
            value={pace}
            onChange={(event) => setPace(event.target.value)}
            className="h-11 w-full rounded-lg border border-input bg-background px-3 text-[13px] font-semibold text-foreground outline-none focus:border-primary"
          >
            <option>Relaxed</option>
            <option>Average</option>
            <option>Brisk</option>
          </select>
        </label>
        <button type="submit" className="h-11 w-full rounded-lg bg-primary text-[13px] font-bold text-primary-foreground">
          {saved ? "Profile saved" : "Save profile"}
        </button>
      </form>

      <div className="overflow-hidden rounded-xl border border-border bg-card shadow-soft">
        {[
          { icon: Bell, label: "Route alerts", value: "On" },
          { icon: ShieldCheck, label: "Privacy", value: "Review" },
        ].map((item, index) => (
          <button
            key={item.label}
            type="button"
            className={`flex h-14 w-full items-center gap-3 px-4 text-left ${index ? "border-t border-border" : ""}`}
          >
            <item.icon className="size-4 text-muted-foreground" aria-hidden="true" />
            <span className="flex-1 text-[13px] font-bold text-foreground">{item.label}</span>
            <span className="text-[11px] font-semibold text-muted-foreground">{item.value}</span>
            <ChevronRight className="size-4 text-muted-foreground" aria-hidden="true" />
          </button>
        ))}
      </div>
      <p className="px-1 text-[10px] font-medium leading-relaxed text-muted-foreground">
         Profile changes are kept for this demo session. Account sync will be connected to your profile service.
      </p>
    </motion.div>
  );
}