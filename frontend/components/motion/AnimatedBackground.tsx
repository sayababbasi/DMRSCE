'use client';

import React from 'react';

interface AnimatedBackgroundProps {
  className?: string;
}

const particles = Array.from({ length: 15 }, (_, i) => ({
  id: i,
  cx: `${5 + Math.round((i * 6.5) % 90)}%`,
  cy: `${5 + Math.round((i * 7.3) % 85)}%`,
  r: 1.5 + (i % 3) * 0.8,
  opacity: 0.3 + (i % 4) * 0.075,
  duration: 8 + (i % 5) * 2,
  delay: i * 0.4,
  xAmp: 15 + (i % 4) * 8,
  yAmp: 12 + (i % 3) * 7,
}));

export default function AnimatedBackground({ className }: AnimatedBackgroundProps) {
  return (
    <div
      className={className}
      style={{
        position: 'absolute',
        inset: 0,
        overflow: 'hidden',
        pointerEvents: 'none',
        zIndex: 0,
      }}
      aria-hidden="true"
    >
      <style>{`
        @keyframes particleFloat0  { 0%,100%{transform:translate(0,0)}  50%{transform:translate(15px,-12px)} }
        @keyframes particleFloat1  { 0%,100%{transform:translate(0,0)}  50%{transform:translate(-20px,14px)} }
        @keyframes particleFloat2  { 0%,100%{transform:translate(0,0)}  50%{transform:translate(18px,16px)} }
        @keyframes particleFloat3  { 0%,100%{transform:translate(0,0)}  50%{transform:translate(-12px,-18px)} }
        @keyframes particleFloat4  { 0%,100%{transform:translate(0,0)}  50%{transform:translate(22px,-10px)} }
        @keyframes particleFloat5  { 0%,100%{transform:translate(0,0)}  50%{transform:translate(-18px,20px)} }
        @keyframes particleFloat6  { 0%,100%{transform:translate(0,0)}  50%{transform:translate(10px,22px)} }
        @keyframes particleFloat7  { 0%,100%{transform:translate(0,0)}  50%{transform:translate(-24px,-8px)} }
        @keyframes particleFloat8  { 0%,100%{transform:translate(0,0)}  50%{transform:translate(16px,-20px)} }
        @keyframes particleFloat9  { 0%,100%{transform:translate(0,0)}  50%{transform:translate(-10px,16px)} }
        @keyframes particleFloat10 { 0%,100%{transform:translate(0,0)}  50%{transform:translate(20px,12px)} }
        @keyframes particleFloat11 { 0%,100%{transform:translate(0,0)}  50%{transform:translate(-16px,-22px)} }
        @keyframes particleFloat12 { 0%,100%{transform:translate(0,0)}  50%{transform:translate(14px,18px)} }
        @keyframes particleFloat13 { 0%,100%{transform:translate(0,0)}  50%{transform:translate(-20px,10px)} }
        @keyframes particleFloat14 { 0%,100%{transform:translate(0,0)}  50%{transform:translate(12px,-16px)} }

        @keyframes blobPulse1 {
          0%,100% { transform: scale(1);   opacity: 0.18; }
          50%      { transform: scale(1.15); opacity: 0.26; }
        }
        @keyframes blobPulse2 {
          0%,100% { transform: scale(1);    opacity: 0.14; }
          50%      { transform: scale(1.2);  opacity: 0.22; }
        }
        @keyframes blobPulse3 {
          0%,100% { transform: scale(1.05); opacity: 0.16; }
          50%      { transform: scale(0.9);  opacity: 0.24; }
        }

        @keyframes connLine {
          0%,100% { opacity: 0.06; }
          50%      { opacity: 0.14; }
        }

        @media (prefers-reduced-motion: reduce) {
          .ab-particle,
          .ab-blob,
          .ab-conn-line {
            animation-play-state: paused !important;
          }
        }
      `}</style>

      {/* SVG layer: grid + particles + connection lines */}
      <svg
        width="100%"
        height="100%"
        xmlns="http://www.w3.org/2000/svg"
        style={{ position: 'absolute', inset: 0 }}
      >
        <defs>
          <pattern
            id="bg-grid"
            width="60"
            height="60"
            patternUnits="userSpaceOnUse"
            patternTransform="perspective(600) rotateX(20deg)"
          >
            <path
              d="M 60 0 L 0 0 0 60"
              fill="none"
              stroke="#6366f1"
              strokeWidth="0.5"
              opacity="0.06"
            />
          </pattern>
        </defs>

        {/* Perspective grid */}
        <rect width="100%" height="100%" fill="url(#bg-grid)" />

        {/* Floating particles */}
        {particles.map((p) => (
          <circle
            key={p.id}
            className="ab-particle"
            cx={p.cx}
            cy={p.cy}
            r={p.r}
            fill="#a78bfa"
            opacity={p.opacity}
            style={{
              animation: `particleFloat${p.id} ${p.duration}s ease-in-out ${p.delay}s infinite`,
            }}
          />
        ))}

        {/* Animated connection lines */}
        <path
          className="ab-conn-line"
          d="M 15% 25% Q 40% 10% 70% 35%"
          stroke="#7c3aed"
          strokeWidth="1"
          fill="none"
          opacity="0.1"
          style={{ animation: 'connLine 6s ease-in-out 0s infinite' }}
        />
        <path
          className="ab-conn-line"
          d="M 80% 15% Q 60% 50% 85% 70%"
          stroke="#6366f1"
          strokeWidth="1"
          fill="none"
          opacity="0.1"
          style={{ animation: 'connLine 8s ease-in-out 1.5s infinite' }}
        />
        <path
          className="ab-conn-line"
          d="M 5% 70% Q 35% 80% 55% 60%"
          stroke="#a78bfa"
          strokeWidth="1"
          fill="none"
          opacity="0.08"
          style={{ animation: 'connLine 7s ease-in-out 3s infinite' }}
        />
      </svg>

      {/* CSS gradient blobs */}
      <div
        className="ab-blob"
        style={{
          position: 'absolute',
          top: '-10%',
          left: '-5%',
          width: '55%',
          height: '55%',
          borderRadius: '50%',
          background:
            'radial-gradient(circle, rgba(124,58,237,0.22) 0%, rgba(99,102,241,0.08) 60%, transparent 80%)',
          animation: 'blobPulse1 10s ease-in-out 0s infinite',
          transformOrigin: 'center',
        }}
      />
      <div
        className="ab-blob"
        style={{
          position: 'absolute',
          bottom: '-15%',
          right: '-10%',
          width: '60%',
          height: '60%',
          borderRadius: '50%',
          background:
            'radial-gradient(circle, rgba(99,102,241,0.18) 0%, rgba(167,139,250,0.06) 65%, transparent 85%)',
          animation: 'blobPulse2 13s ease-in-out 2s infinite',
          transformOrigin: 'center',
        }}
      />
      <div
        className="ab-blob"
        style={{
          position: 'absolute',
          top: '40%',
          left: '35%',
          width: '45%',
          height: '45%',
          borderRadius: '50%',
          background:
            'radial-gradient(circle, rgba(167,139,250,0.14) 0%, rgba(124,58,237,0.04) 70%, transparent 90%)',
          animation: 'blobPulse3 11s ease-in-out 1s infinite',
          transformOrigin: 'center',
        }}
      />
    </div>
  );
}
