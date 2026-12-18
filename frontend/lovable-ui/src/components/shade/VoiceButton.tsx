import { LoaderCircle, Mic, Square } from "lucide-react";
import { motion } from "motion/react";
import { useRef, useState } from "react";
import { transcribeSpeech } from "@/lib/transcribe.functions";
import { cn } from "@/lib/utils";

interface VoiceButtonProps {
  onText: (text: string) => void;
  className?: string;
  title?: string;
}

function encodeWav(chunks: Float32Array[], sampleRate: number): Blob {
  const total = chunks.reduce((sum, chunk) => sum + chunk.length, 0);
  const samples = new Float32Array(total);
  let offset = 0;
  for (const chunk of chunks) {
    samples.set(chunk, offset);
    offset += chunk.length;
  }
  const buffer = new ArrayBuffer(44 + samples.length * 2);
  const view = new DataView(buffer);
  const writeText = (pos: number, text: string) => {
    for (let i = 0; i < text.length; i++) view.setUint8(pos + i, text.charCodeAt(i));
  };
  writeText(0, "RIFF");
  view.setUint32(4, 36 + samples.length * 2, true);
  writeText(8, "WAVE");
  writeText(12, "fmt ");
  view.setUint32(16, 16, true);
  view.setUint16(20, 1, true);
  view.setUint16(22, 1, true);
  view.setUint32(24, sampleRate, true);
  view.setUint32(28, sampleRate * 2, true);
  view.setUint16(32, 2, true);
  view.setUint16(34, 16, true);
  writeText(36, "data");
  view.setUint32(40, samples.length * 2, true);
  let pos = 44;
  for (const sample of samples) {
    const clamped = Math.max(-1, Math.min(1, sample));
    view.setInt16(pos, clamped < 0 ? clamped * 0x8000 : clamped * 0x7fff, true);
    pos += 2;
  }
  return new Blob([buffer], { type: "audio/wav" });
}

type State = "idle" | "recording" | "thinking";

export default function VoiceButton({ onText, className, title = "Say a place" }: VoiceButtonProps) {
  const [state, setState] = useState<State>("idle");
  const [note, setNote] = useState("");
  const session = useRef<{
    stream: MediaStream;
    ctx: AudioContext;
    node: ScriptProcessorNode;
    source: MediaStreamAudioSourceNode;
    chunks: Float32Array[];
  } | null>(null);

  const start = async () => {
    setNote("");
    let stream: MediaStream;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    } catch {
      setNote("Microphone access is needed.");
      return;
    }
    const ctx = new AudioContext();
    const source = ctx.createMediaStreamSource(stream);
    const node = ctx.createScriptProcessor(4096, 1, 1);
    const chunks: Float32Array[] = [];
    node.onaudioprocess = (event) => chunks.push(new Float32Array(event.inputBuffer.getChannelData(0)));
    source.connect(node);
    node.connect(ctx.destination);
    session.current = { stream, ctx, node, source, chunks };
    setState("recording");
  };

  const stop = async () => {
    const active = session.current;
    session.current = null;
    if (!active) return setState("idle");
    active.stream.getTracks().forEach((track) => track.stop());
    active.node.disconnect();
    active.source.disconnect();
    const blob = encodeWav(active.chunks, active.ctx.sampleRate);
    await active.ctx.close().catch(() => {});
    if (blob.size < 4096) {
      setState("idle");
      setNote("No speech detected. Try again.");
      return;
    }
    setState("thinking");
    try {
      const bytes = new Uint8Array(await blob.arrayBuffer());
      let binary = "";
      for (let i = 0; i < bytes.length; i += 8192) {
        binary += String.fromCharCode(...bytes.subarray(i, i + 8192));
      }
      const result = await transcribeSpeech({
        data: { audioBase64: btoa(binary), mimeType: "audio/wav" },
      });
      if (result.text) onText(result.text);
      else setNote("No place was detected.");
    } catch {
      setNote("Voice input is unavailable. Try again.");
    } finally {
      setState("idle");
    }
  };

  return (
    <div className={cn("relative shrink-0", className)}>
      <motion.button
        type="button"
        whileTap={{ scale: 0.92 }}
        title={title}
        aria-label={title}
        onClick={() => (state === "recording" ? stop() : state === "idle" ? start() : undefined)}
        className={cn(
          "grid size-9 place-items-center rounded-lg transition-colors",
          state === "recording" ? "bg-destructive text-destructive-foreground" : state === "thinking" ? "bg-secondary text-secondary-foreground" : "bg-muted text-muted-foreground",
        )}
      >
        {state === "recording" ? <Square className="size-3.5 fill-current" /> : state === "thinking" ? <LoaderCircle className="size-4 animate-spin" /> : <Mic className="size-4" />}
      </motion.button>
      {state === "recording" || note ? (
        <span className="absolute right-0 top-full z-20 mt-1 whitespace-nowrap rounded-full bg-ink/85 px-2 py-0.5 text-[10px] font-bold text-cream">
          {state === "recording" ? "Listening. Tap to stop." : note}
        </span>
      ) : null}
    </div>
  );
}
