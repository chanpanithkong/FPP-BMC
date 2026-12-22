"use client";

import { useEffect, useRef } from "react";

/**
 * HID keyboard-wedge barcode/QR scanner hook (<50ms inter-keystroke capture).
 * Ignores normal human typing inside inputs unless the rapid burst ends with Enter.
 */
export function useBarcodeScanner(onScan: (code: string) => void, enabled = true) {
  const bufRef = useRef("");
  const lastRef = useRef(0);
  const cbRef = useRef(onScan);
  cbRef.current = onScan;

  useEffect(() => {
    if (!enabled) return;
    const onKeyDown = (e: KeyboardEvent) => {
      const now = performance.now();
      if (e.key === "Enter") {
        const code = bufRef.current.trim();
        bufRef.current = "";
        if (code.length >= 4 && now - lastRef.current < 80) {
          e.preventDefault();
          cbRef.current(code);
        }
        return;
      }
      if (e.key.length === 1 && !e.ctrlKey && !e.metaKey && !e.altKey) {
        if (now - lastRef.current > 50) {
          bufRef.current = "";
        }
        bufRef.current += e.key;
        lastRef.current = now;
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [enabled]);
}
