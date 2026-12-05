"use client";

/**
 * Animação da rede de apoio (Lottie, D22): ela no centro e as pessoas aparecendo ao redor.
 * Usa o player "light" (só SVG, sem expressões nem eval: compatível com a CSP). Toca uma vez;
 * com "reduzir movimento" ligado no aparelho, mostra direto o quadro final.
 */

import { useEffect, useRef } from "react";
import data from "./anim/rede.json";

export function RedeAnim({ size = 132 }: { size?: number }) {
  const box = useRef<HTMLDivElement>(null);
  useEffect(() => {
    let alive = true;
    let destroy: (() => void) | null = null;
    void import("lottie-web/build/player/lottie_light").then(({ default: lottie }) => {
      if (!alive || !box.current) return;
      const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      const anim = lottie.loadAnimation({
        container: box.current,
        renderer: "svg",
        loop: false,
        autoplay: !reduce,
        animationData: structuredClone(data),
        rendererSettings: { preserveAspectRatio: "xMidYMid meet" },
      });
      if (reduce) anim.goToAndStop(anim.totalFrames - 1, true);
      destroy = () => anim.destroy();
    });
    return () => {
      alive = false;
      destroy?.();
    };
  }, []);
  return <div ref={box} className="rede-anim" style={{ width: size, height: size }} aria-hidden="true" />;
}
