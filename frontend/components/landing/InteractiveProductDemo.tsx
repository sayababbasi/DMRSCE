'use client';

import React, { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  FileText,
  Play,
  Pause,
  RotateCcw,
  Sparkles,
  CheckCircle2,
  Database,
  ArrowRight,
  ShieldCheck,
  Search,
  MessageSquare,
} from 'lucide-react';
import Link from 'next/link';

const MotionDiv = motion.div as any;

type DemoStep = 0 | 1 | 2 | 3;

export default function InteractiveProductDemo() {
  const [step, setStep] = useState<DemoStep>(0);
  const [isPlaying, setIsPlaying] = useState<boolean>(true);
  const [progress, setProgress] = useState(0);

  const stepsMeta = [
    {
      title: '1. Ingest & Chunking',
      desc: 'PDF document parsed into 32 semantic vector chunks with metadata.',
    },
    {
      title: '2. Local Hybrid Search',
      desc: 'Dense + Sparse embedding retrieval via local Qdrant collection.',
    },
    {
      title: '3. Grounded Synthesis',
      desc: 'Local Mistral LLM generates citation-backed analysis in real time.',
    },
    {
      title: '4. Multi-Depth Output',
      desc: 'Instant generation of Short, Medium, and Leitner flashcards.',
    },
  ];

  // Auto-advancing timeline
  useEffect(() => {
    if (!isPlaying) return;

    const interval = setInterval(() => {
      setProgress((prev) => {
        if (prev >= 100) {
          setStep((currentStep) => ((currentStep + 1) % 4) as DemoStep);
          return 0;
        }
        return prev + 2.5;
      });
    }, 100);

    return () => clearInterval(interval);
  }, [isPlaying, step]);

  const handleStepClick = (idx: DemoStep) => {
    setStep(idx);
    setProgress(0);
  };

  return (
    <div className="w-full bg-slate-950 text-white rounded-3xl border border-slate-800 shadow-2xl overflow-hidden relative">
      {/* Background ambient lighting */}
      <div className="absolute -top-32 -left-32 w-80 h-80 bg-violet-600/15 rounded-full blur-[100px] pointer-events-none" />
      <div className="absolute -bottom-32 -right-32 w-80 h-80 bg-indigo-600/15 rounded-full blur-[100px] pointer-events-none" />

      {/* Top Demo Bar */}
      <div className="px-6 py-4 border-b border-slate-800 flex flex-wrap items-center justify-between gap-4 bg-slate-900/60 backdrop-blur-md">
        <div className="flex items-center gap-3">
          <span className="flex h-2.5 w-2.5 relative">
            <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75" />
            <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-emerald-500" />
          </span>
          <span className="text-xs font-mono font-semibold tracking-wider uppercase text-slate-300">
            Interactive RAG Pipeline Simulator
          </span>
          <span className="text-[10px] px-2 py-0.5 rounded-full bg-slate-800 text-slate-400 border border-slate-700">
            Sandbox Demo Data
          </span>
        </div>

        {/* Playback Controls */}
        <div className="flex items-center gap-2">
          <button
            onClick={() => setIsPlaying(!isPlaying)}
            className="p-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 transition-colors"
            title={isPlaying ? 'Pause Simulation' : 'Play Simulation'}
          >
            {isPlaying ? <Pause className="w-3.5 h-3.5" /> : <Play className="w-3.5 h-3.5" />}
          </button>
          <button
            onClick={() => {
              setStep(0);
              setProgress(0);
            }}
            className="p-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 transition-colors"
            title="Restart Simulation"
          >
            <RotateCcw className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>

      {/* Step Progress Headers */}
      <div className="grid grid-cols-2 md:grid-cols-4 border-b border-slate-800/80 bg-slate-900/30">
        {stepsMeta.map((s, idx) => {
          const isActive = step === idx;
          return (
            <button
              key={idx}
              onClick={() => handleStepClick(idx as DemoStep)}
              className={`p-4 text-left transition-all relative ${
                isActive ? 'bg-slate-900/80' : 'hover:bg-slate-900/40 opacity-70'
              }`}
            >
              <div className="flex items-center justify-between mb-1.5">
                <span className={`text-xs font-bold ${isActive ? 'text-violet-400' : 'text-slate-400'}`}>
                  {s.title}
                </span>
                {idx < step && <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />}
              </div>
              <p className="text-[11px] text-slate-400 leading-relaxed hidden sm:block">{s.desc}</p>

              {/* Progress bar line under active step */}
              {isActive && (
                <div
                  className="absolute bottom-0 left-0 h-[2px] bg-gradient-to-r from-violet-500 to-indigo-500 transition-all duration-100"
                  style={{ width: `${progress}%` }}
                />
              )}
            </button>
          );
        })}
      </div>

      {/* Main Interactive Screen Canvas */}
      <div className="p-6 md:p-8 min-h-[360px] flex flex-col justify-center">
        <AnimatePresence mode="wait">
          {step === 0 && (
            <MotionDiv
              key="step-0"
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -12 }}
              transition={{ duration: 0.3 }}
              className="grid md:grid-cols-2 gap-6 items-center"
            >
              <div className="space-y-4">
                <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-indigo-500/10 border border-indigo-500/20 text-indigo-300 text-xs font-semibold">
                  <FileText className="w-3.5 h-3.5" />
                  Source Document Ingestion
                </div>
                <h3 className="text-xl md:text-2xl font-bold text-white">
                  Extracting Semantic Tokens from Academic Research
                </h3>
                <p className="text-slate-400 text-sm leading-relaxed">
                  Documents are split into recursive character chunks with 10% overlap to preserve mathematical formulations and tabular citations before vectorization.
                </p>
                <div className="flex items-center gap-4 text-xs font-mono text-slate-400">
                  <span className="flex items-center gap-1.5">
                    <span className="w-2 h-2 rounded-full bg-indigo-400" />
                    Chunk size: 512 tokens
                  </span>
                  <span className="flex items-center gap-1.5">
                    <span className="w-2 h-2 rounded-full bg-emerald-400" />
                    Overlap: 64 tokens
                  </span>
                </div>
              </div>

              {/* Simulated Chunk Visualization */}
              <div className="bg-slate-900 rounded-2xl border border-slate-800 p-5 space-y-3 font-mono text-xs">
                <div className="flex items-center justify-between text-slate-400 pb-2 border-b border-slate-800 text-[11px]">
                  <span>File: Deep_Residual_Learning.pdf</span>
                  <span className="text-emerald-400 font-semibold">Parsed</span>
                </div>
                <div className="p-3 rounded-xl bg-slate-950 border border-slate-800 text-slate-300 space-y-1">
                  <span className="text-[10px] text-violet-400 uppercase tracking-wider block">Chunk #12</span>
                  <p className="text-[11px] leading-relaxed">
                    &ldquo;Formally, denoting the desired underlying mapping as H(x), we let the stacked layers approximate another mapping F(x) := H(x) - x...&rdquo;
                  </p>
                </div>
                <div className="p-3 rounded-xl bg-slate-950/60 border border-slate-800/60 text-slate-400 space-y-1">
                  <span className="text-[10px] text-indigo-400 uppercase tracking-wider block">Chunk #13</span>
                  <p className="text-[11px] leading-relaxed">
                    &ldquo;The formulation of F(x) + x can be realized by feedforward neural networks with shortcut connections...&rdquo;
                  </p>
                </div>
              </div>
            </MotionDiv>
          )}

          {step === 1 && (
            <MotionDiv
              key="step-1"
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -12 }}
              transition={{ duration: 0.3 }}
              className="grid md:grid-cols-2 gap-6 items-center"
            >
              <div className="space-y-4">
                <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-violet-500/10 border border-violet-500/20 text-violet-300 text-xs font-semibold">
                  <Database className="w-3.5 h-3.5" />
                  Qdrant Vector Cosine Ranking
                </div>
                <h3 className="text-xl md:text-2xl font-bold text-white">
                  Hybrid Search: Dense Vectors + BM25 Lexical Keyword
                </h3>
                <p className="text-slate-400 text-sm leading-relaxed">
                  Queries pass through a reciprocal rank fusion reranker. Top matches with confidence scores above 0.88 are selected for zero-hallucination context injection.
                </p>
                <div className="p-3 rounded-xl bg-violet-950/30 border border-violet-800/40 text-xs text-violet-200">
                  User Question: &ldquo;Why do residual shortcut connections prevent gradient degradation?&rdquo;
                </div>
              </div>

              {/* Vector Match Ranks */}
              <div className="space-y-2.5">
                {[
                  { id: 'Chunk #12', score: '0.942', text: 'Identity mapping bypasses vanishing gradients in deep layers.' },
                  { id: 'Chunk #14', score: '0.918', text: 'Zero parameter addition allows standard backprop solvers.' },
                  { id: 'Chunk #08', score: '0.884', text: 'Empirical verification on ImageNet with 152-layer depth.' },
                ].map((item, i) => (
                  <div
                    key={i}
                    className="flex items-center justify-between p-3 rounded-xl bg-slate-900 border border-slate-800 hover:border-violet-500/40 transition-colors"
                  >
                    <div>
                      <span className="text-[10px] font-mono text-violet-400 block">{item.id}</span>
                      <p className="text-xs text-slate-300 font-sans mt-0.5">{item.text}</p>
                    </div>
                    <span className="text-xs font-mono font-bold text-emerald-400 bg-emerald-950/50 px-2 py-1 rounded border border-emerald-800/50">
                      {item.score}
                    </span>
                  </div>
                ))}
              </div>
            </MotionDiv>
          )}

          {step === 2 && (
            <MotionDiv
              key="step-2"
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -12 }}
              transition={{ duration: 0.3 }}
              className="space-y-4 max-w-3xl mx-auto w-full"
            >
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <Sparkles className="w-4 h-4 text-violet-400" />
                  <span className="text-xs font-mono text-slate-400">Synthesizing Answer with Local Mistral 7B</span>
                </div>
                <span className="text-xs font-mono text-emerald-400">Latency: 1.4s · 0 External API Calls</span>
              </div>

              <div className="p-5 rounded-2xl bg-slate-900 border border-slate-800 text-sm leading-relaxed space-y-3">
                <p className="text-slate-200">
                  Residual shortcut connections resolve gradient degradation by providing an alternate gradient highway. When performing backpropagation:
                </p>
                <div className="p-3 rounded-xl bg-slate-950 border border-slate-800 font-mono text-xs text-indigo-300">
                  ∂E / ∂x = (∂E / ∂H) · (∂F / ∂x + 1)
                </div>
                <p className="text-slate-300 text-xs">
                  Even if the learned weight gradient <span className="font-mono text-violet-300">∂F/∂x</span> vanishes towards zero, the constant <span className="font-mono text-emerald-300">+1</span> term guarantees that gradient signals propagate back through arbitrary depths without diminishing.
                </p>
                <div className="pt-2 flex items-center gap-2 text-[11px] font-mono text-slate-400">
                  <span className="px-2 py-0.5 rounded bg-violet-950 text-violet-300 border border-violet-800">
                    Source: [Chunk #12, p. 3]
                  </span>
                  <span className="px-2 py-0.5 rounded bg-slate-800 text-slate-300">
                    Confidence: 98.4%
                  </span>
                </div>
              </div>
            </MotionDiv>
          )}

          {step === 3 && (
            <MotionDiv
              key="step-3"
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -12 }}
              transition={{ duration: 0.3 }}
              className="grid sm:grid-cols-3 gap-4"
            >
              <div className="p-4 rounded-2xl bg-slate-900 border border-slate-800 space-y-2">
                <span className="text-xs font-bold text-violet-400 uppercase tracking-wider block">Short Executive</span>
                <p className="text-xs text-slate-300 leading-relaxed">
                  Deep ResNets utilize parameter-free identity identity shortcuts to prevent vanishing gradients, enabling stable training up to 1000+ layers.
                </p>
              </div>

              <div className="p-4 rounded-2xl bg-slate-900 border border-indigo-500/30 space-y-2">
                <span className="text-xs font-bold text-indigo-400 uppercase tracking-wider block">Leitner Flashcard</span>
                <p className="text-xs text-slate-200 font-semibold">Q: What mathematical guarantee does F(x) + x provide?</p>
                <p className="text-[11px] text-slate-400">Box 1 · Review tomorrow</p>
              </div>

              <div className="p-4 rounded-2xl bg-slate-900 border border-slate-800 space-y-2">
                <span className="text-xs font-bold text-emerald-400 uppercase tracking-wider block">Adaptive Quiz</span>
                <p className="text-xs text-slate-300">4 multiple-choice verification questions generated from verified chunks.</p>
                <span className="text-[10px] text-emerald-400 font-mono">100% Chunk-Aligned</span>
              </div>
            </MotionDiv>
          )}
        </AnimatePresence>
      </div>

      {/* Bottom CTA Banner */}
      <div className="px-6 py-4 border-t border-slate-800/80 bg-slate-900/40 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-2 text-xs text-slate-400">
          <ShieldCheck className="w-4 h-4 text-emerald-400" />
          <span>All processing runs strictly inside your local container instance. Zero telemetry.</span>
        </div>
        <Link
          href="/auth/signup"
          className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-violet-600 hover:bg-violet-700 text-white text-xs font-semibold transition-all hover:shadow-lg hover:shadow-violet-500/20"
        >
          <span>Run Real Workspace</span>
          <ArrowRight className="w-3.5 h-3.5" />
        </Link>
      </div>
    </div>
  );
}
