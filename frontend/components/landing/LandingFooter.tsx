'use client';

import React from 'react';
import Link from 'next/link';
import { ShieldCheck } from 'lucide-react';

export const LandingFooter: React.FC = () => {
  return (
    <footer className="border-t border-slate-200 bg-slate-900 text-slate-300 pt-16 pb-10">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-10 pb-12 border-b border-slate-800">
          {/* Brand */}
          <div className="md:col-span-2 space-y-4">
            <div className="inline-flex items-center bg-white rounded-xl px-3.5 py-2 shadow-sm">
              <img
                src="/dmrsce-logo.png"
                alt="DMRSCE"
                className="h-8 w-auto object-contain"
              />
            </div>
            <p className="text-sm text-slate-400 max-w-md leading-relaxed">
              Deep Multimodal Retrieval &amp; Question-Answering System. Analyze PDFs, YouTube lectures, code snippets, and study decks locally with verifiable RAG citations.
            </p>
            <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-slate-800 border border-slate-700 text-xs text-emerald-300">
              <ShieldCheck className="w-4 h-4" />
              Local-First Architecture · Privacy Preserved
            </div>
          </div>

          {/* Product */}
          <div>
            <h4 className="text-xs font-bold uppercase tracking-wider text-slate-400 mb-4">
              Product
            </h4>
            <ul className="space-y-2.5 text-sm">
              <li><a href="#features" className="hover:text-white transition-colors">Features</a></li>
              <li><a href="#use-cases" className="hover:text-white transition-colors">Use Cases</a></li>
              <li><a href="#how-it-works" className="hover:text-white transition-colors">How It Works</a></li>
              <li><a href="#pricing" className="hover:text-white transition-colors">Pricing Preview</a></li>
              <li><a href="#faq" className="hover:text-white transition-colors">FAQ</a></li>
            </ul>
          </div>

          {/* Workspace */}
          <div>
            <h4 className="text-xs font-bold uppercase tracking-wider text-slate-400 mb-4">
              Workspace
            </h4>
            <ul className="space-y-2.5 text-sm">
              <li><Link href="/auth/login" className="hover:text-white transition-colors">Sign In</Link></li>
              <li><Link href="/auth/signup" className="hover:text-white transition-colors">Contact Administration</Link></li>
              <li><Link href="/dashboard/pdf" className="hover:text-white transition-colors">PDF Intelligence</Link></li>
              <li><Link href="/dashboard/youtube" className="hover:text-white transition-colors">YouTube Analysis</Link></li>
              <li><Link href="/dashboard/help" className="hover:text-white transition-colors">Help &amp; Docs</Link></li>
            </ul>
          </div>
        </div>

        <div className="pt-8 flex flex-col sm:flex-row justify-between items-center gap-4 text-xs text-slate-500">
          <p>© {new Date().getFullYear()} D-MRSCE Research Platform. All rights reserved.</p>
          <p>SaaS subscription &amp; billing tiers are UI-only previews with no real charges.</p>
        </div>
      </div>
    </footer>
  );
};
