import "leaflet/dist/leaflet.css";
import L from "leaflet";
import { useEffect, useMemo } from "react";
import { MapContainer, Marker, Polyline, TileLayer, useMap } from "react-leaflet";
import type { Candidate, RouteResponse, Segment } from "@/types/shaderoute";

export interface RouteMarker {
  id: string;
  emoji: string;
  kind: string;
  tone: "cool" | "water" | "sun" | "warm";
  position: [number, number];
  segment: Segment;
}

function midpoint(points: [number, number][]): [number, number] {
  const point = points[Math.floor(points.length / 2)] ?? points[0]!;
  return [point[0], point[1]];
}

function nudge(position: [number, number], index: number): [number, number] {
  const offset = (index % 3) * 0.00016;
  return [position[0] + offset, position[1] - offset];
}

/** Emoji markers for the hyperlocal stuff along one candidate. */
export function markersFor(candidate: Candidate): RouteMarker[] {
  const markers: RouteMarker[] = [];
  candidate.segments.forEach((segment, index) => {
    const base = midpoint(segment.points);
    const push = (emoji: string, kind: string, tone: RouteMarker["tone"]) =>
      markers.push({
        id: `${segment.id}-${kind}`,
        emoji,
        kind,
        tone,
        position: nudge(base, markers.length + index),
        segment,
      });
    if (segment.trees >= 4) push("🌳", "Tree canopy", "cool");
    if (segment.water_fountain) push("⛲", "Water fountain", "water");
    if (segment.cooling_center) push("❄️", "Cooling center", "water");
    if (segment.bus_stop_shelter && segment.shelter_has_shade) push("🚏", "Shaded bus stop", "cool");
    if (segment.bus_stop_shelter && !segment.shelter_has_shade) push("🥵", "Unshaded bus stop", "warm");
    if (segment.shade_fraction < 0.3) push("☀️", "Baking in direct sun", "sun");
  });
  return markers;
}

function emojiIcon(marker: RouteMarker, active: boolean) {
  return L.divIcon({
    className: "shade-marker-wrap",
    html: `<span class="shade-marker tone-${marker.tone}${active ? " is-active" : ""}">${marker.emoji}</span>`,
    iconSize: [38, 38],
    iconAnchor: [19, 19],
  });
}

function endpointIcon(kind: "origin" | "destination", name: string) {
  return L.divIcon({
    className: "shade-endpoint-wrap",
    html: `<span class="shade-endpoint ${kind}"><b>${kind === "origin" ? "◉" : "🏁"}</b><i>${name}</i></span>`,
    iconSize: [18, 18],
    iconAnchor: [9, 9],
  });
}

function FitRoute({ response, bottomPad }: { response: RouteResponse; bottomPad: number }) {
  const map = useMap();
  useEffect(() => {
    const points = response.candidates.flatMap((c) => c.segments.flatMap((s) => s.points));
    if (points.length < 2) return;
    map.fitBounds(points as [number, number][], {
      paddingTopLeft: [34, 92],
      paddingBottomRight: [34, bottomPad],
      animate: true,
    });
  }, [map, response, bottomPad]);
  return null;
}

export interface RouteMapProps {
  response: RouteResponse;
  selectedId: string;
  activeMarkerId: string | null;
  bottomPad?: number;
  onSelectCandidate: (id: string) => void;
  onPickMarker: (marker: RouteMarker) => void;
}

export default function RouteMap({
  response,
  selectedId,
  activeMarkerId,
  bottomPad = 54,
  onSelectCandidate,
  onPickMarker,
}: RouteMapProps) {
  const { od_pair, candidates, recommendation } = response;
  const selected = candidates.find((c) => c.id === selectedId) ?? candidates[0]!;
  const markers = useMemo(() => markersFor(selected), [selected]);

  const center: [number, number] = [
    (od_pair.origin.lat + od_pair.destination.lat) / 2,
    (od_pair.origin.lng + od_pair.destination.lng) / 2,
  ];

  return (
    <MapContainer center={center} zoom={15} zoomControl={false} attributionControl className="h-full w-full">
      <TileLayer
        url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
      />
      <FitRoute response={response} bottomPad={bottomPad} />

      {candidates.map((candidate) => {
        const isSelected = candidate.id === selected.id;
        const isWinner = candidate.id === recommendation.recommended_path_id;
        const line = candidate.segments.flatMap((s) => s.points as [number, number][]);
        const color = isWinner ? "var(--happy)" : isSelected ? "var(--coral)" : "var(--slate-line)";
        return (
          <Polyline
            key={candidate.id}
            positions={line}
            pathOptions={{
              color,
              weight: isSelected ? 9 : 5,
              opacity: isSelected ? 1 : 0.55,
              dashArray: isSelected ? undefined : "2 9",
              lineCap: "round",
              lineJoin: "round",
              className: isSelected ? "route-line is-selected" : "route-line",
            }}
            eventHandlers={{ click: () => onSelectCandidate(candidate.id) }}
          />
        );
      })}

      {markers.map((marker) => (
        <Marker
          key={marker.id}
          position={marker.position}
          icon={emojiIcon(marker, marker.id === activeMarkerId)}
          eventHandlers={{ click: () => onPickMarker(marker) }}
        />
      ))}

      <Marker
        position={[od_pair.origin.lat, od_pair.origin.lng]}
        icon={endpointIcon("origin", od_pair.origin.name)}
        interactive={false}
      />
      <Marker
        position={[od_pair.destination.lat, od_pair.destination.lng]}
        icon={endpointIcon("destination", od_pair.destination.name)}
        interactive={false}
      />
    </MapContainer>
  );
}
