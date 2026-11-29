'use client';

import React from 'react';
import Link from 'next/link';
import { ShieldCheck, Heart, Terminal, Database, FileText, Video, Cpu } from 'lucide-react';
import LogoReveal from '@/components/motion/LogoReveal';

export const LandingFooter: React.FC = () => {
  return (
    <footer className="border-t border-slate-800 bg-slate-950 text-slate-300 pt-20 pb-12 relative overflow-hidden">
      {/* Soft ambient violet glow at bottom */}
      <div className="absolute bottom-0 left-1/2 -translate-x-1/2 w-[700px] h-[250px] bg-violet-600/10 rounded-full blur-[140px] pointer-events-none" />

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 relative z-10">
        <div className="grid grid-cols-1 md:grid-cols-5 gap-10 pb-14 border-b border-slate-800/80">
          {/* Brand Info */}
          <div className="md:col-span-2 space-y-4">
            <div className="inline-flex items-center">
              <LogoReveal size="sm" isStatic={true} />
            </div>
            <p className="text-sm text-slate-400 max-w-sm leading-relaxed">
              Deep Multimodal Retrieval &amp; Summarization Chat Engine. Grounding academic papers, lectures, and source code into verifiable local intelligence.
            </p>
            <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-slate-900 border border-slate-800 text-xs text-emerald-400 font-mono">
              <ShieldCheck className="w-4 h-4" />
              <span>Zero external cloud transmission · 100% Local</span>
            </div>
          </div>

          {/* Multimodal Engines */}
          <div>
            <h4 className="text-xs font-bold uppercase tracking-wider text-slate-300 mb-4 font-mono">
              Intelligence
            </h4>
            <ul className="space-y-2.5 text-sm text-slate-400">
              <li><a href="#features" className="hover:text-violet-300 transition-colors">PDF RAG Parser</a></li>
              <li><a href="#features" className="hover:text-violet-300 transition-colors">Whisper Audio Transcription</a></li>
              <li><a href="#features" className="hover:text-violet-300 transition-colors">Local Qdrant Embeddings</a></li>
              <li><a href="#features" className="hover:text-violet-300 transition-colors">Monaco Code Reviewer</a></li>
              <li><a href="#features" className="hover:text-violet-300 transition-colors">Leitner Memory Boxes</a></li>
            </ul>
          </div>

          {/* Interactive Navigation */}
          <div>
            <h4 className="text-xs font-bold uppercase tracking-wider text-slate-300 mb-4 font-mono">
              Product
            </h4>
            <ul className="space-y-2.5 text-sm text-slate-400">
              <li><a href="#demo" className="hover:text-violet-300 transition-colors">Interactive Pipeline</a></li>
              <li><a href="#how-it-works" className="hover:text-violet-300 transition-colors">Architecture Flow</a></li>
              <li><a href="#pricing" className="hover:text-violet-300 transition-colors">SaaS Plan Comparison</a></li>
              <li><a href="#faq" className="hover:text-violet-300 transition-colors">Research FAQ</a></li>
              <li><Link href="/auth/login" className="hover:text-violet-300 transition-colors">Terminal Login</Link></li>
            </ul>
          </div>

          {/* Academic / Open Source */}
          <div>
            <h4 className="text-xs font-bold uppercase tracking-wider text-slate-300 mb-4 font-mono">
              Project
            </h4>
            <ul className="space-y-2.5 text-sm text-slate-400">
              <li>
                <a
                  href="https://github.com/sayababbasi/DMRSCE"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="hover:text-violet-300 transition-colors inline-flex items-center gap-1.5"
                >
                  <span>GitHub Repository</span>
                </a>
              </li>
              <li><span className="text-slate-500">FastAPI ML Backend</span></li>
              <li><span className="text-slate-500">Next.js 15 App Router</span></li>
              <li><span className="text-slate-500">Final Year Project</span></li>
            </ul>
          </div>
        </div>

        {/* Bottom copyright & attribution */}
        <div className="pt-8 flex flex-col sm:flex-row items-center justify-between gap-4 text-xs text-slate-500">
          <p>© {new Date().getFullYear()} DMRSCE. Deep Multimodal Retrieval and Summarization Chat Engine.</p>
          <div className="flex items-center gap-6">
            <span className="font-mono text-slate-400">v2.4 Production</span>
            <span className="text-slate-600">·</span>
            <span>Architected for Local Privacy</span>
          </div>
        </div>
      </div>
    </footer>
  );
};
