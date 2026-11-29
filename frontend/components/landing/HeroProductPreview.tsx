'use client';

import React, { useState } from 'react';
import { motion } from 'framer-motion';
import {
  FileText,
  Video,
  BookOpen,
  Code2,
  Sparkles,
  CheckCircle2,
  ShieldCheck,
  Mic,
  Volume2,
} from 'lucide-react';

const MotionDiv = motion.div as any;

type PreviewTab = 'pdf' | 'youtube' | 'study' | 'code';

export const HeroProductPreview: React.FC = () => {
  const [activeTab, setActiveTab] = useState<PreviewTab>('pdf');

  const tabs: Array<{ id: PreviewTab; label: string; icon: any }> = [
    { id: 'pdf', label: 'PDF RAG', icon: FileText },
    { id: 'youtube', label: 'Video AI', icon: Video },
    { id: 'study', label: 'Study Studio', icon: BookOpen },
    { id: 'code', label: 'Code Review', icon: Code2 },
  ];

  return (
    <div className="relative">
      {/* Glow backdrop */}
      <div className="absolute -inset-4 bg-gradient-to-tr from-indigo-500/20 via-violet-500/15 to-rose-500/20 rounded-[2rem] blur-2xl -z-10" />

      <div className="bg-white rounded-3xl border border-slate-200/90 shadow-2xl shadow-indigo-950/10 overflow-hidden">
        {/* Mock Browser Top Chrome */}
        <div className="bg-slate-900 px-5 py-3.5 flex items-center justify-between border-b border-slate-800">
          <div className="flex items-center gap-2">
            <span className="w-3 h-3 rounded-full bg-rose-500/90" />
            <span className="w-3 h-3 rounded-full bg-amber-400/90" />
            <span className="w-3 h-3 rounded-full bg-emerald-400/90" />
            <span className="ml-3 text-[11px] font-mono text-slate-400 hidden sm:inline">
              dmrsce.local/dashboard/workspace
            </span>
          </div>
          <div className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 text-[10px] font-semibold">
            <ShieldCheck className="w-3 h-3" />
            Local LLM Active
          </div>
        </div>

        {/* Interactive Mode Switcher */}
        <div className="px-4 py-3 bg-slate-50 border-b border-slate-200/80 flex flex-wrap gap-1.5">
          {tabs.map((tab) => {
            const Icon = tab.icon;
            const active = activeTab === tab.id;
            return (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-semibold transition-all ${
                  active
                    ? 'bg-indigo-600 text-white shadow-sm'
                    : 'bg-white text-slate-600 border border-slate-200 hover:border-indigo-200 hover:text-indigo-600'
                }`}
              >
                <Icon className="w-3.5 h-3.5" />
                {tab.label}
              </button>
            );
          })}
        </div>

        {/* Interactive Workspace Preview Body */}
        <div className="p-5 sm:p-6 bg-gradient-to-b from-white to-slate-50/70 min-h-[340px] flex flex-col justify-between">
          {activeTab === 'pdf' && (
            <MotionDiv
              key="pdf"
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              className="space-y-4"
            >
              <div className="flex items-center justify-between p-3 rounded-xl bg-teal-50/80 border border-teal-200/70">
                <div className="flex items-center gap-3">
                  <div className="w-9 h-9 rounded-lg bg-teal-600 text-white flex items-center justify-center">
                    <FileText className="w-4 h-4" />
                  </div>
                  <div>
                    <p className="text-xs font-bold text-slate-900">
                      Attention_Is_All_You_Need.pdf
                    </p>
                    <p className="text-[11px] text-teal-700">42 semantic chunks · Qdrant indexed</p>
                  </div>
                </div>
                <span className="text-[10px] font-bold uppercase px-2 py-0.5 rounded-full bg-white text-teal-700 border border-teal-200">
                  Preview
                </span>
              </div>

              <div className="space-y-3">
                <div className="flex justify-end">
                  <div className="bg-indigo-600 text-white text-xs px-4 py-2.5 rounded-2xl rounded-tr-sm max-w-[82%] shadow-sm">
                    How does multi-head attention improve representation capacity?
                  </div>
                </div>
                <div className="bg-slate-100 border border-slate-200/80 rounded-2xl rounded-tl-sm p-4 space-y-2.5">
                  <p className="text-xs text-slate-700 leading-relaxed">
                    Multi-head attention projects queries, keys, and values across parallel learned subspaces, enabling the model to jointly attend to information from different positions simultaneously.
                  </p>
                  <div className="flex items-center justify-between pt-2 border-t border-slate-200/80">
                    <span className="text-[10px] font-semibold text-indigo-600 bg-indigo-50 px-2 py-0.5 rounded-full">
                      Verified Source · Chunk #14 (p. 4)
                    </span>
                    <div className="flex items-center gap-2 text-slate-400">
                      <Mic className="w-3.5 h-3.5" />
                      <Volume2 className="w-3.5 h-3.5" />
                    </div>
                  </div>
                </div>
              </div>
            </MotionDiv>
          )}

          {activeTab === 'youtube' && (
            <MotionDiv
              key="youtube"
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              className="space-y-4"
            >
              <div className="flex items-center gap-3 p-3 rounded-xl bg-rose-50/80 border border-rose-200/70">
                <div className="w-9 h-9 rounded-lg bg-rose-600 text-white flex items-center justify-center">
                  <Video className="w-4 h-4" />
                </div>
                <div className="flex-1 min-w-0">
                  <p className="text-xs font-bold text-slate-900 truncate">
                    Stanford CS229 — Lecture 7: Transformers & Retrieval
                  </p>
                  <p className="text-[11px] text-rose-700">Whisper Transcribed · 54:18 · 68 segments</p>
                </div>
              </div>

              <div className="grid grid-cols-3 gap-2">
                {['Short', 'Medium', 'Detailed'].map((mode, idx) => (
                  <div
                    key={mode}
                    className={`p-2.5 rounded-xl border text-center ${
                      idx === 1
                        ? 'bg-indigo-50 border-indigo-300 text-indigo-700'
                        : 'bg-white border-slate-200 text-slate-600'
                    }`}
                  >
                    <p className="text-xs font-bold">{mode}</p>
                    <p className="text-[10px] opacity-75">Summary Mode</p>
                  </div>
                ))}
              </div>

              <div className="p-4 rounded-xl bg-white border border-slate-200 space-y-2">
                <div className="flex items-center gap-2 text-xs font-bold text-slate-800">
                  <CheckCircle2 className="w-4 h-4 text-emerald-500" />
                  Key Lecture Takeaways Extracted
                </div>
                <ul className="space-y-1.5 text-xs text-slate-600">
                  <li className="flex items-center gap-2">
                    <span className="w-1.5 h-1.5 rounded-full bg-indigo-500" />
                    <span>[12:40] Dense retrieval vs. BM25 hybrid scoring</span>
                  </li>
                  <li className="flex items-center gap-2">
                    <span className="w-1.5 h-1.5 rounded-full bg-indigo-500" />
                    <span>[29:15] Cross-encoder reranking latency trade-offs</span>
                  </li>
                </ul>
              </div>
            </MotionDiv>
          )}

          {activeTab === 'study' && (
            <MotionDiv
              key="study"
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              className="space-y-4"
            >
              <div className="p-5 rounded-2xl bg-gradient-to-br from-indigo-50 via-white to-violet-50 border border-indigo-200 text-center space-y-2">
                <span className="inline-block text-[10px] font-bold uppercase tracking-wider text-indigo-600 bg-white px-2.5 py-0.5 rounded-full border border-indigo-100">
                  Leitner Box 3 · Active Recall
                </span>
                <p className="text-sm font-bold text-slate-900">
                  What problem does HyDE (Hypothetical Document Embeddings) solve?
                </p>
                <p className="text-xs text-slate-500">
                  Generates a hypothetical answer first to bridge query-document semantic mismatch.
                </p>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div className="p-3 rounded-xl bg-white border border-slate-200">
                  <p className="text-[11px] text-slate-500">Flashcard Mastery</p>
                  <p className="text-lg font-bold text-slate-900">Box 1 → 5</p>
                </div>
                <div className="p-3 rounded-xl bg-white border border-slate-200">
                  <p className="text-[11px] text-slate-500">Adaptive Quiz Mode</p>
                  <p className="text-lg font-bold text-indigo-600">Instant Explanations</p>
                </div>
              </div>
            </MotionDiv>
          )}

          {activeTab === 'code' && (
            <MotionDiv
              key="code"
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              className="space-y-3"
            >
              <div className="p-3.5 rounded-xl bg-slate-900 text-slate-200 font-mono text-[11px] leading-relaxed">
                <div className="text-slate-400 mb-1"># Python · AI Code Review Studio</div>
                <div>def retrieve_chunks(query, top_k=5):</div>
                <div className="pl-4 text-emerald-400">return reranker.rank(hybrid_search(query, top_k))</div>
              </div>
              <div className="grid grid-cols-3 gap-2 text-center">
                <div className="p-2.5 rounded-xl bg-emerald-50 border border-emerald-200">
                  <p className="text-xs font-bold text-emerald-700">0 Bugs</p>
                  <p className="text-[10px] text-emerald-600">Diagnostics</p>
                </div>
                <div className="p-2.5 rounded-xl bg-indigo-50 border border-indigo-200">
                  <p className="text-xs font-bold text-indigo-700">94 / 100</p>
                  <p className="text-[10px] text-indigo-600">Quality Score</p>
                </div>
                <div className="p-2.5 rounded-xl bg-amber-50 border border-amber-200">
                  <p className="text-xs font-bold text-amber-700">2 Tips</p>
                  <p className="text-[10px] text-amber-600">Refactors</p>
                </div>
              </div>
            </MotionDiv>
          )}

          {/* Footer Strip inside Preview */}
          <div className="mt-4 pt-3 border-t border-slate-200/80 flex items-center justify-between text-[11px] text-slate-500">
            <span className="flex items-center gap-1.5">
              <Sparkles className="w-3.5 h-3.5 text-indigo-600" />
              Interactive UI Showcase
            </span>
            <span>Mistral · Llama · Whisper · Qdrant</span>
          </div>
        </div>
      </div>
    </div>
  );
};
