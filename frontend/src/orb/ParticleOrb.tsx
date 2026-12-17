import { forwardRef, useEffect, useImperativeHandle, useRef } from "react";
import { fibonacciSphere } from "./orbMath";
import { ORB_CONFIG } from "./orbConfig";

type Props = {
  state: string;
  amplitudeRef: { current: number };
};

export type ParticleOrbHandle = {
  pulse(): void;
};

const ParticleOrb = forwardRef<ParticleOrbHandle, Props>(({ state, amplitudeRef }, ref) => {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const pulseRef = useRef(0);

  useImperativeHandle(ref, () => ({
    pulse: () => { pulseRef.current = 1; },
  }));

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const context = canvas.getContext("2d");
    if (!context) return;

    const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;
    const mobile = matchMedia("(max-width: 599px)").matches;
    const count = reduced ? ORB_CONFIG.reducedPoints : mobile ? ORB_CONFIG.mobilePoints : ORB_CONFIG.desktopPoints;
    const points = fibonacciSphere(count);
    let frame = 0;
    let last = performance.now();
    let angleY = 0;
    let size = 0;
    let width = 0;
    let height = 0;
    let disposed = false;

    const resize = () => {
      const rect = canvas.getBoundingClientRect();
      const dpr = Math.min(devicePixelRatio || 1, ORB_CONFIG.maxDpr);
      width = rect.width;
      height = rect.height;
      canvas.width = Math.max(1, Math.round(width * dpr));
      canvas.height = Math.max(1, Math.round(height * dpr));
      context.setTransform(dpr, 0, 0, dpr, 0, 0);
      size = Math.min(width, height) * 0.34;
    };
    const observer = new ResizeObserver(resize);
    observer.observe(canvas);
    resize();

    const draw = (now: number) => {
      if (disposed || document.hidden) { frame = 0; return; }
      const delta = Math.min(now - last, ORB_CONFIG.clampDeltaMs);
      last = now;
      const amplitude = Math.min(1, amplitudeRef.current);
      angleY += delta * (state === "listening" ? 0.00035 : 0.00012);
      pulseRef.current *= 0.92;
      context.clearRect(0, 0, width, height);

      const cx = width / 2;
      const cy = height / 2;
      const cosY = Math.cos(angleY);
      const sinY = Math.sin(angleY);
      const active = state === "listening" || state === "generating" || state === "speaking";
      const pulse = 1 + amplitude * (active ? 0.08 : 0) + pulseRef.current * 0.06;
      const themeLight = document.documentElement.dataset.theme === "light";
      for (let i = 0; i < count; i++) {
        const offset = i * 3;
        const x = points[offset];
        const y = points[offset + 1];
        const z = points[offset + 2];
        const rx = x * cosY - z * sinY;
        const rz = x * sinY + z * cosY;
        const depth = (rz + 1) * 0.5;
        const radial = 1 + (active ? amplitude * (0.035 + ((i * 17) % 11) / 220) : 0);
        const px = cx + rx * size * pulse * radial;
        const py = cy + y * size * pulse * radial;
        const dot = 0.6 + depth * 1.2;
        context.globalAlpha = 0.18 + depth * (themeLight ? 0.55 : 0.72);
        context.fillStyle = themeLight ? "#1b1c1e" : "#ececec";
        context.beginPath();
        context.arc(px, py, dot, 0, Math.PI * 2);
        context.fill();
      }
      context.globalAlpha = 1;
      if (!reduced) frame = requestAnimationFrame(draw);
    };
    if (!reduced) frame = requestAnimationFrame(draw);
    else draw(performance.now());
    return () => {
      disposed = true;
      observer.disconnect();
      cancelAnimationFrame(frame);
    };
  }, [state, amplitudeRef]);

  return (
    <canvas
      ref={canvasRef}
      className="particle-orb"
      role="img"
      aria-label={`Voice orb: ${state}`}
    />
  );
});

export default ParticleOrb;
