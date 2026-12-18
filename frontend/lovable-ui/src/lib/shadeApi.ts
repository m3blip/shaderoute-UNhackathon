/**
 * Single integration point for the ShadeRoute backend.
 *
 *   GET  {API_BASE_URL}/od-pairs  -> OdPair[]
 *   POST {API_BASE_URL}/route     -> RouteResponse
 *
 * By default this talks to the FastAPI backend. In dev, "/api" is proxied to
 * it by vite.config.ts, so there is no CORS or port coupling. Override with
 * VITE_API_BASE_URL when the backend lives somewhere else, or set
 * VITE_USE_MOCK=true to run the UI standalone against the built in mock.
 */
import { computeRoute, OD_PAIRS } from "@/lib/mockRouteEngine";
import { snapWalkingPaths } from "@/lib/walkPath.functions";
import type { OdPair, RouteRequest, RouteResponse } from "@/types/shaderoute";

export const API_BASE_URL = import.meta.env["VITE_API_BASE_URL"] ?? "/api";

export const USE_MOCK = import.meta.env["VITE_USE_MOCK"] === "true";

const wait = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms));

export async function getOdPairs(): Promise<OdPair[]> {
  if (USE_MOCK) {
    await wait(120);
    return OD_PAIRS;
  }
  const response = await fetch(`${API_BASE_URL}/od-pairs`);
  if (!response.ok) throw new Error("Could not load trips");
  return (await response.json()) as OdPair[];
}

/** Replaces straight demo shapes with real sidewalk geometry when available. */
async function withRealPaths(response: RouteResponse): Promise<RouteResponse> {
  const legs = response.candidates.flatMap((candidate) =>
    candidate.segments.map((segment) => ({ id: segment.id, points: segment.points })),
  );
  try {
    const { paths } = await snapWalkingPaths({ data: { legs } });
    return {
      ...response,
      candidates: response.candidates.map((candidate) => ({
        ...candidate,
        segments: candidate.segments.map((segment) => ({
          ...segment,
          points: paths[segment.id] ?? segment.points,
        })),
      })),
    };
  } catch {
    return response;
  }
}

export async function getRoute(request: RouteRequest): Promise<RouteResponse> {
  if (USE_MOCK) {
    await wait(320);
    return withRealPaths(computeRoute(request));
  }
  const response = await fetch(`${API_BASE_URL}/route`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify(request),
  });
  if (!response.ok) throw new Error("Could not build a route");
  // Deliberately NOT snapped to sidewalks. The backend's waypoints are drawn by
  // hand and are not a walkable path, so forcing a pedestrian router through them
  // wanders badly: Bryant Park to Grand Central routes 1495 m to cover a 669 m
  // walk, doubling back over itself and contradicting the time the app reports.
  // Real geometry should come from the router generating the routes (roadmap step
  // 5), not from snapping approximate shapes onto it.
  return (await response.json()) as RouteResponse;
}
