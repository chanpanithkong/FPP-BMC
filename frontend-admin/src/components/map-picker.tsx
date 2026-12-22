"use client";

import React, { useEffect, useRef, useState } from "react";
import { LocateFixed } from "lucide-react";
import { useAuth } from "@/components/auth-provider";
import { Button } from "@/components/ui";

const KEY = process.env.NEXT_PUBLIC_GOOGLE_MAPS_KEY || "";
const CAMBODIA = { lat: 12.57, lng: 104.99 };

/* eslint-disable @typescript-eslint/no-explicit-any */
let loading: Promise<any> | null = null;

function googleMaps(): Promise<any> {
  loading ??= new Promise((resolve, reject) => {
    const w = window as any;
    w.kfMapReady = () => resolve(w.google.maps);
    const s = document.createElement("script");
    s.src = `https://maps.googleapis.com/maps/api/js?key=${encodeURIComponent(KEY)}&loading=async&callback=kfMapReady`;
    s.async = true;
    s.onerror = () => {
      loading = null;
      reject(new Error("map"));
    };
    document.head.appendChild(s);
  });
  return loading;
}

/** Fills latitude and longitude from a tap on the map or from the phone's position. Typing them stays possible (SRS 21.3). */
export function MapPicker({ lat, lng, onPick }: { lat: string; lng: string; onPick: (lat: string, lng: string) => void }) {
  const { tr } = useAuth();
  const box = useRef<HTMLDivElement>(null);
  const view = useRef<{ map: any; marker: any } | null>(null);
  const pick = useRef(onPick);
  pick.current = onPick;
  const [note, setNote] = useState("");
  const [failed, setFailed] = useState(!KEY);

  useEffect(() => {
    if (!KEY) return;
    let live = true;
    googleMaps()
      .then((maps) => {
        if (!live || !box.current) return;
        const map = new maps.Map(box.current, { center: CAMBODIA, zoom: 7, streetViewControl: false, mapTypeControl: true });
        view.current = { map, marker: new maps.Marker({ map }) };
        map.addListener("click", (e: any) => pick.current(e.latLng.lat().toFixed(6), e.latLng.lng().toFixed(6)));
        show(lat, lng);
      })
      .catch(() => live && setFailed(true));
    return () => {
      live = false;
    };
    // The map is created once; later changes move the marker below.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const show = (a: string, b: string) => {
    const at = { lat: Number(a), lng: Number(b) };
    if (!view.current || !a || !b || !Number.isFinite(at.lat) || !Number.isFinite(at.lng)) return;
    view.current.marker.setPosition(at);
    view.current.map.panTo(at);
    if (view.current.map.getZoom() < 13) view.current.map.setZoom(15);
  };
  useEffect(() => show(lat, lng), [lat, lng]);

  const here = () => {
    // Browsers share the position only on secure pages.
    if (!window.isSecureContext || !navigator.geolocation) return setNote(tr("This browser cannot share the position here. Type the numbers instead."));
    setNote(tr("Finding your position..."));
    navigator.geolocation.getCurrentPosition(
      (p) => {
        onPick(p.coords.latitude.toFixed(6), p.coords.longitude.toFixed(6));
        setNote(tr("Position set, accurate to about {m} m", { m: Math.round(p.coords.accuracy) }));
      },
      () => setNote(tr("The position was not found. Type the numbers instead.")),
      { enableHighAccuracy: true, timeout: 15000 }
    );
  };

  return (
    <div className="space-y-2">
      {!failed && <div ref={box} className="h-64 w-full overflow-hidden rounded-lg border border-border bg-muted" />}
      <div className="flex flex-wrap items-center gap-2">
        <Button type="button" size="sm" variant="outline" onClick={here}><LocateFixed className="size-4" /> {tr("Use my current position")}</Button>
        <span role="status" className="text-xs text-muted-foreground khmer-safe">{note || (failed ? tr("Or type latitude and longitude, and describe a landmark.") : tr("Tap the map to place the pin."))}</span>
      </div>
    </div>
  );
}
