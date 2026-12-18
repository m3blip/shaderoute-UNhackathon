/**
 * Place lookup for the "where are we going" fields.
 *
 * Uses the free Photon geocoder, biased to New York City. No key needed.
 */
import { createServerFn } from "@tanstack/react-start";
import { z } from "zod";

const schema = z.object({ query: z.string().min(2).max(120) });

export interface PlaceHit {
  name: string;
  detail: string;
  lat: number;
  lng: number;
}

export const searchPlaces = createServerFn({ method: "POST" })
  .inputValidator((data: unknown) => schema.parse(data))
  .handler(async ({ data }): Promise<{ places: PlaceHit[] }> => {
    const url = new URL("https://photon.komoot.io/api/");
    url.searchParams.set("q", data.query);
    url.searchParams.set("limit", "6");
    url.searchParams.set("lat", "40.758");
    url.searchParams.set("lon", "-73.9855");
    url.searchParams.set("lang", "en");
    try {
      const res = await fetch(url);
      if (!res.ok) return { places: [] };
      const json = (await res.json()) as {
        features?: {
          geometry?: { coordinates?: [number, number] };
          properties?: Record<string, string>;
        }[];
      };
      const places = (json.features ?? [])
        .map((feature) => {
          const coords = feature.geometry?.coordinates;
          const props = feature.properties ?? {};
          if (!coords) return null;
          const detail = [props["street"], props["city"], props["state"]].filter(Boolean).join(", ");
          return {
            name: props["name"] ?? props["street"] ?? "Unnamed spot",
            detail,
            lat: coords[1],
            lng: coords[0],
          } satisfies PlaceHit;
        })
        .filter((item): item is PlaceHit => item !== null)
        .filter((item) => Math.abs(item.lat - 40.73) < 0.7 && Math.abs(item.lng + 73.95) < 0.7);
      return { places };
    } catch {
      return { places: [] };
    }
  });
