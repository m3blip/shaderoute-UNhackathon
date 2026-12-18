/**
 * Voice input for the place fields.
 *
 * Takes a short WAV recording from the browser and returns the spoken text.
 * Backend integration point: swap the model or provider here only.
 */
import { createServerFn } from "@tanstack/react-start";
import { z } from "zod";

const schema = z.object({
  audioBase64: z.string().min(64).max(8_000_000),
  mimeType: z.string().min(3).max(60).default("audio/wav"),
});

export const transcribeSpeech = createServerFn({ method: "POST" })
  .inputValidator((data: unknown) => schema.parse(data))
  .handler(async ({ data }): Promise<{ text: string }> => {
    const apiKey = process.env["LOVABLE_API_KEY"];
    if (!apiKey) throw new Error("Voice input is not configured yet.");

    const binary = Uint8Array.from(atob(data.audioBase64), (char) => char.charCodeAt(0));
    const ext = data.mimeType.includes("webm") ? "webm" : data.mimeType.includes("mp4") ? "mp4" : "wav";

    const form = new FormData();
    form.append("model", "google/gemini-3.5-transcribe");
    form.append("file", new Blob([binary], { type: data.mimeType }), `speech.${ext}`);

    const res = await fetch("https://ai.gateway.lovable.dev/v1/audio/transcriptions", {
      method: "POST",
      headers: { Authorization: `Bearer ${apiKey}` },
      body: form,
    });

    if (!res.ok) {
      const detail = await res.text().catch(() => "");
      console.error(`Transcription failed [${res.status}]: ${detail}`);
      throw new Error(`Could not hear that clearly [${res.status}]`);
    }

    const json = (await res.json()) as { text?: string };
    return { text: (json.text ?? "").trim() };
  });
