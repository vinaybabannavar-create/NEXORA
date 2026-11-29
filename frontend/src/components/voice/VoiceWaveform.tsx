"use client";

import { useEffect, useRef } from "react";

type VoiceWaveformProps = {
  state: "idle" | "listening" | "processing" | "speaking";
  className?: string;
};

export default function VoiceWaveform({ state, className = "" }: VoiceWaveformProps) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    let animationFrameId: number;
    let phase = 0;

    const render = () => {
      ctx.clearRect(0, 0, canvas.width, canvas.height);

      const width = canvas.width;
      const height = canvas.height;
      const centerY = height / 2;

      // Parameters based on state
      let bars = 16;
      let amplitude = 2;
      let color = "rgba(100, 116, 139, 0.4)"; // Slate

      if (state === "listening") {
        amplitude = 12;
        color = "rgba(56, 189, 248, 0.9)"; // Sky / Cyan
        phase += 0.08;
      } else if (state === "processing") {
        amplitude = 6;
        color = "rgba(168, 85, 247, 0.8)"; // Purple
        phase += 0.05;
      } else if (state === "speaking") {
        amplitude = 14;
        color = "rgba(129, 140, 248, 0.95)"; // Indigo / Violet
        phase += 0.09;
      } else {
        amplitude = 2;
        phase += 0.02;
      }

      const barWidth = Math.max(3, (width - (bars - 1) * 3) / bars);

      for (let i = 0; i < bars; i++) {
        const x = i * (barWidth + 3);
        // Calculate smooth waving height
        const wave = Math.sin(phase + i * 0.45);
        const barHeight = Math.max(4, Math.abs(wave) * amplitude + 3);

        ctx.fillStyle = color;
        ctx.beginPath();
        // Rounded bar
        const radius = barWidth / 2;
        const topY = centerY - barHeight / 2;
        ctx.roundRect(x, topY, barWidth, barHeight, radius);
        ctx.fill();
      }

      animationFrameId = requestAnimationFrame(render);
    };

    render();

    return () => {
      cancelAnimationFrame(animationFrameId);
    };
  }, [state]);

  return (
    <canvas
      ref={canvasRef}
      width={120}
      height={32}
      className={`inline-block ${className}`}
      aria-label={`Voice waveform: ${state}`}
    />
  );
}
