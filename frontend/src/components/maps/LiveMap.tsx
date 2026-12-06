"use client";

import React, { useEffect, useRef } from "react";
import { Incident } from "@/types";

interface LiveMapProps {
  incidents: Incident[];
}

export function LiveMap({ incidents }: LiveMapProps) {
  const mapRef = useRef<HTMLDivElement>(null);
  const verifiedIncidents = incidents.filter(
    (i) => i.location_verified && i.latitude !== null && i.longitude !== null
  );

  useEffect(() => {
    if (!mapRef.current || typeof window === "undefined") return;
    let mapInstance: import("leaflet").Map | null = null;

    import("leaflet").then((L) => {
      if (!mapRef.current) return;
      mapInstance = L.map(mapRef.current).setView([22.5726, 88.3639], 6);
      L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
        attribution: "&copy; OpenStreetMap contributors",
      }).addTo(mapInstance);

      verifiedIncidents.forEach((inc) => {
        if (inc.latitude !== null && inc.longitude !== null) {
          L.circleMarker([inc.latitude, inc.longitude], {
            radius: 8,
            color: inc.priority === "critical" ? "#ef4444" : "#f97316",
            fillOpacity: 0.8,
          })
            .bindPopup(`<strong>${inc.id}</strong><br/>${inc.location_normalized || ""}<br/>Priority: ${inc.priority}`)
            .addTo(mapInstance!);
        }
      });
    });

    return () => {
      if (mapInstance) {
        mapInstance.remove();
      }
    };
  }, [verifiedIncidents]);

  return (
    <div className="space-y-3">
      <div className="rounded-lg border border-amber-500/40 bg-amber-950/20 p-3 text-xs text-amber-200">
        <strong>Verified Coordinates Policy:</strong> Only incidents with independently verified geographic coordinates are plotted. Guessed or unverified AI locations are never plotted. Currently plotted: <strong>{verifiedIncidents.length}</strong>.
      </div>
      <div
        ref={mapRef}
        className="h-[420px] w-full rounded-xl border border-slate-700 bg-slate-900"
        aria-label="Live Verified Incident Map"
      />
    </div>
  );
}
