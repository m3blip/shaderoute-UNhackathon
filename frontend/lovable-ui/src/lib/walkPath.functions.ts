/**
 * Snaps demo route shapes onto real NYC sidewalks.
 *
 * Tries OpenRouteService first (needs OPENROUTESERVICE_API_KEY), and falls back
 * to the public Valhalla pedestrian router so the map always shows real paths.
 *
 * Both are free third party services that can be slow or throttled, and this is
 * only visual polish on top of geometry the backend already returned. So every
 * call is on a short timeout: if snapping does not land quickly the caller keeps
 * the original shape rather than leaving the map stuck on its loading state.
 */
import { createServerFn } from "@tanstack/react-start";
import { z } from "zod";

const SNAP_TIMEOUT_MS = 6000;

const schema = z.object({
  legs: z
    .array(
      z.object({
        id: z.string(),
        points: z.array(z.tuple([z.number(), z.number()])).min(2),
      }),
    )
    .min(1)
    .max(40),
});

type Leg = { id: string; points: [number, number][] };

function decodePolyline6(encoded: string): [number, number][] {
  const points: [number, number][] = [];
  let index = 0;
  let lat = 0;
  let lng = 0;
  while (index < encoded.length) {
    for (const axis of ["lat", "lng"] as const) {
      let result = 0;
      let shift = 0;
      let byte: number;
      do {
        byte = encoded.charCodeAt(index++) - 63;
        result |= (byte & 0x1f) << shift;
        shift += 5;
      } while (byte >= 0x20);
      const delta = result & 1 ? ~(result >> 1) : result >> 1;
      if (axis === "lat") lat += delta;
      else lng += delta;
    }
    points.push([lat / 1e6, lng / 1e6]);
  }
  return points;
}

async function viaOrs(leg: Leg, key: string): Promise<[number, number][] | null> {
  try {
    const res = await fetch("https://api.openrouteservice.org/v2/directions/foot-walking/geojson", {
      method: "POST",
      headers: { Authorization: key, "Content-Type": "application/json" },
      body: JSON.stringify({ coordinates: leg.points.map(([lat, lng]) => [lng, lat]) }),
      signal: AbortSignal.timeout(SNAP_TIMEOUT_MS),
    });
    if (!res.ok) return null;
    const data = (await res.json()) as {
      features?: { geometry?: { coordinates?: [number, number][] } }[];
    };
    const coords = data.features?.[0]?.geometry?.coordinates;
    if (!coords || coords.length < 2) return null;
    return coords.map(([lng, lat]) => [lat, lng] as [number, number]);
  } catch {
    return null;
  }
}

async function viaValhalla(leg: Leg): Promise<[number, number][] | null> {
  try {
    const res = await fetch("https://valhalla1.openstreetmap.de/route", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        locations: leg.points.map(([lat, lng], index) => ({
          lat,
          lon: lng,
          type: index === 0 || index === leg.points.length - 1 ? "break" : "through",
        })),
        costing: "pedestrian",
        directions_type: "none",
      }),
      signal: AbortSignal.timeout(SNAP_TIMEOUT_MS),
    });
    if (!res.ok) return null;
    const data = (await res.json()) as { trip?: { legs?: { shape?: string }[] } };
    const shapes = data.trip?.legs?.map((item) => item.shape).filter(Boolean) as string[] | undefined;
    if (!shapes?.length) return null;
    const points = shapes.flatMap((shape) => decodePolyline6(shape));
    return points.length >= 2 ? points : null;
  } catch {
    return null;
  }
}

export const snapWalkingPaths = createServerFn({ method: "POST" })
  .inputValidator((data: unknown) => schema.parse(data))
  .handler(async ({ data }) => {
    const key = process.env["OPENROUTESERVICE_API_KEY"];
    const out: Record<string, [number, number][]> = {};
    let orsWorks = Boolean(key);

    await Promise.all(
      data.legs.map(async (leg) => {
        let path: [number, number][] | null = null;
        if (orsWorks && key) {
          path = await viaOrs(leg as Leg, key);
          if (!path) orsWorks = false;
        }
        if (!path) path = await viaValhalla(leg as Leg);
        if (path) out[leg.id] = path;
      }),
    );

    return { paths: out };
  });
