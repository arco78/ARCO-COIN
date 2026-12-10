import React, { useEffect, useRef, useState } from 'react';
import { CoinSkin } from '../types/game';

interface WinterBackdropProps {
  activeSkin: CoinSkin;
  isTurbo: boolean;
  snowEnabled?: boolean;
}

interface Snowflake {
  x: number;
  y: number;
  r: number;
  speedY: number;
  speedX: number;
  opacity: number;
  swayPhase: number;
}

const CHRISTMAS_WALLPAPER_URL = '/src/assets/images/christmas_bg_desktop_1796921699281.jpg';

export const WinterBackdrop: React.FC<WinterBackdropProps> = ({
  activeSkin,
  isTurbo,
  snowEnabled = true,
}) => {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const [imgFailed, setImgFailed] = useState(false);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    if (!snowEnabled) {
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      return;
    }

    const prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    let width = window.innerWidth;
    let height = window.innerHeight;
    const dpr = Math.min(1.5, window.devicePixelRatio || 1);

    const setupSize = () => {
      width = window.innerWidth;
      height = window.innerHeight;
      canvas.width = Math.floor(width * dpr);
      canvas.height = Math.floor(height * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    };
    setupSize();

    window.addEventListener('resize', setupSize);

    const count = Math.min(64, Math.max(28, Math.floor(width / 24)));
    const flakes: Snowflake[] = Array.from({ length: count }, () => ({
      x: Math.random() * width,
      y: Math.random() * height,
      r: 0.9 + Math.random() * 2.2,
      speedY: 0.35 + Math.random() * 0.9,
      speedX: (Math.random() - 0.5) * 0.35,
      opacity: 0.3 + Math.random() * 0.6,
      swayPhase: Math.random() * Math.PI * 2,
    }));

    let animId = 0;

    const draw = () => {
      ctx.clearRect(0, 0, width, height);

      for (let i = 0; i < flakes.length; i++) {
        const f = flakes[i];
        if (!prefersReducedMotion) {
          f.swayPhase += 0.014;
          f.y += f.speedY * (isTurbo ? 1.8 : 1);
          f.x += f.speedX + Math.sin(f.swayPhase) * 0.22;

          if (f.y > height + 8) {
            f.y = -8;
            f.x = Math.random() * width;
          }
          if (f.x > width + 8) f.x = -8;
          if (f.x < -8) f.x = width + 8;
        }

        ctx.beginPath();
        ctx.arc(f.x, f.y, f.r, 0, Math.PI * 2);
        ctx.fillStyle = `rgba(224, 242, 254, ${f.opacity})`;
        ctx.fill();
      }

      if (!prefersReducedMotion) {
        animId = requestAnimationFrame(draw);
      }
    };

    draw();

    return () => {
      window.removeEventListener('resize', setupSize);
      cancelAnimationFrame(animId);
    };
  }, [isTurbo, snowEnabled]);

  return (
    <div className="pointer-events-none fixed inset-0 overflow-hidden z-0" aria-hidden="true">
      {/* Fallback Deep Arctic Night Sky Base */}
      <div
        className="absolute inset-0"
        style={{
          background:
            'radial-gradient(135% 95% at 50% -10%, #13345E 0%, #081830 46%, #020612 100%)',
        }}
      />

      {/* Photorealistic Christmas Night Wallpaper */}
      {!imgFailed && (
        <img
          src={CHRISTMAS_WALLPAPER_URL}
          alt="Christmas snowy pine night background"
          referrerPolicy="no-referrer"
          onError={() => setImgFailed(true)}
          className="absolute inset-0 w-full h-full object-cover object-center scale-[1.02]"
        />
      )}

      {/* Light Scrim so Christmas lights shine vividly through 100% transparent glass */}
      <div
        className="absolute inset-0"
        style={{
          background:
            'radial-gradient(circle at 50% 42%, rgba(4, 10, 22, 0.16) 0%, rgba(3, 7, 17, 0.34) 100%)',
        }}
      />

      {/* Dynamic Skin Ambient Aurora Behind Center Coin */}
      <div
        className="absolute left-1/2 top-[44%] w-[500px] h-[500px] rounded-full blur-[95px] transition-all duration-700 opacity-55 animate-aurora will-change-transform"
        style={{
          background: isTurbo
            ? 'radial-gradient(circle, rgba(249,115,22,0.55) 0%, rgba(239,68,68,0.28) 45%, transparent 72%)'
            : `radial-gradient(circle, ${activeSkin.auraColor} 0%, rgba(56,189,248,0.16) 48%, transparent 72%)`,
        }}
      />

      {/* Snowfall Canvas */}
      <canvas ref={canvasRef} className="absolute inset-0 w-full h-full" />
    </div>
  );
};
