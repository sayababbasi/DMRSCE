'use client';

import React from 'react';
import { motion } from 'framer-motion';

const MotionDiv = motion.div as any;

export const DocumentIllustration: React.FC<{ className?: string }> = ({ className = '' }) => {
  return (
    <div className={`relative w-full aspect-[4/3] max-w-[420px] mx-auto flex items-center justify-center ${className}`}>
      {/* Background glow */}
      <div className="absolute inset-0 bg-indigo-500/10 rounded-3xl filter blur-2xl -z-10" />

      {/* Layer 3 - Back page */}
      <MotionDiv
        animate={{ rotate: [-4, -6, -4], y: [0, -3, 0] }}
        transition={{ repeat: Infinity, duration: 6, ease: 'easeInOut' }}
        className="absolute w-[72%] h-[82%] bg-slate-100 rounded-2xl border border-slate-300 shadow-sm top-[8%] left-[10%]"
      />

      {/* Layer 2 - Middle page */}
      <MotionDiv
        animate={{ rotate: [3, 5, 3], y: [0, 2, 0] }}
        transition={{ repeat: Infinity, duration: 5.5, ease: 'easeInOut' }}
        className="absolute w-[72%] h-[82%] bg-indigo-50/70 rounded-2xl border border-indigo-200/90 shadow-md top-[12%] left-[16%]"
      />

      {/* Layer 1 - Main active interactive document */}
      <div className="relative w-[76%] h-[84%] bg-white rounded-2xl border border-slate-200/90 shadow-xl shadow-indigo-950/5 p-5 flex flex-col justify-between">
        <div>
          <div className="flex items-center justify-between pb-3 border-b border-slate-100">
            <div className="flex items-center gap-2">
              <span className="w-2.5 h-2.5 rounded-full bg-indigo-600" />
              <span className="text-xs font-bold text-slate-800">transformer_architecture.pdf</span>
            </div>
            <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-emerald-50 text-emerald-700 font-semibold border border-emerald-200">
              Indexed
            </span>
          </div>

          {/* Skeleton lines with highlighted chunks */}
          <div className="mt-4 space-y-2.5">
            <div className="w-[90%] h-2.5 bg-slate-100 rounded" />
            <div className="w-full h-2.5 bg-slate-100 rounded" />
            <div className="w-[75%] h-2.5 bg-indigo-100/90 text-indigo-700 rounded px-1.5 py-0 flex items-center">
              <span className="text-[9px] font-medium tracking-tight">Chunk #14: Multi-Head Attention weights</span>
            </div>
            <div className="w-[85%] h-2.5 bg-slate-100 rounded" />
            <div className="w-full h-2.5 bg-violet-100/90 text-violet-700 rounded px-1.5 py-0 flex items-center">
              <span className="text-[9px] font-medium tracking-tight">Chunk #15: Positional encodings math</span>
            </div>
            <div className="w-[60%] h-2.5 bg-slate-100 rounded" />
          </div>
        </div>

        {/* Verification citation badge */}
        <div className="flex items-center justify-between pt-3 border-t border-slate-100 text-[11px] text-slate-500 font-mono">
          <span>Qdrant Score: 0.942</span>
          <span className="text-indigo-600 font-semibold">100% Grounded</span>
        </div>
      </div>
    </div>
  );
};

export const VideoTimelineIllustration: React.FC<{ className?: string }> = ({ className = '' }) => {
  return (
    <div className={`relative w-full aspect-[4/3] max-w-[420px] mx-auto flex items-center justify-center ${className}`}>
      <div className="absolute inset-0 bg-violet-500/10 rounded-3xl filter blur-2xl -z-10" />

      <div className="w-[86%] h-[86%] bg-slate-900 rounded-2xl border border-slate-800 shadow-2xl p-4.5 flex flex-col justify-between text-white">
        {/* Top video header */}
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <span className="w-2.5 h-2.5 rounded-full bg-rose-500 animate-pulse" />
            <span className="text-xs font-semibold text-slate-200">Whisper Transcript Extraction</span>
          </div>
          <span className="text-[10px] font-mono bg-slate-800 px-2 py-0.5 rounded text-violet-300">
            01:24:18
          </span>
        </div>

        {/* Dynamic timeline waveform preview */}
        <div className="my-auto space-y-3">
          <div className="h-14 bg-slate-800/80 rounded-xl p-2 flex items-end gap-1.5 justify-between">
            {[40, 65, 30, 85, 95, 45, 60, 100, 75, 35, 90, 50, 70, 85, 40, 60, 80, 55].map((h, i) => (
              <MotionDiv
                key={i}
                animate={{ height: [`${h * 0.4}%`, `${h * 0.9}%`, `${h * 0.4}%`] }}
                transition={{ repeat: Infinity, duration: 2.2, delay: i * 0.08, ease: 'easeInOut' }}
                className={`w-full rounded-full ${
                  i >= 5 && i <= 9 ? 'bg-gradient-to-t from-violet-500 to-indigo-400' : 'bg-slate-700'
                }`}
              />
            ))}
          </div>

          {/* Timestamped extracted takeaway */}
          <div className="bg-slate-800/90 border border-violet-500/30 rounded-xl p-2.5 text-xs text-slate-300">
            <span className="text-violet-400 font-mono font-semibold mr-2">[14:32]</span>
            Key argument: Backpropagation through time in recurrent layers
          </div>
        </div>

        {/* Bottom controls summary */}
        <div className="flex items-center justify-between text-[11px] text-slate-400 font-mono">
          <span>Confidence: 98.6%</span>
          <span className="text-emerald-400 font-semibold">Ready for Q&A</span>
        </div>
      </div>
    </div>
  );
};
