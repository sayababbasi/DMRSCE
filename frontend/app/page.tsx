'use client';

import React from 'react';
import { motion } from 'framer-motion';
import {
  ArrowRight,
  FileText,
  Video,
  Shield,
  BookOpen,
  Code2,
  Mic,
  GraduationCap,
  Terminal,
  Microscope,
  PlayCircle,
  UploadCloud,
  Database,
  MessageSquareText,
  CheckCircle2,
  Layers,
  Sparkles,
  Cpu,
  Fingerprint,
} from 'lucide-react';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { useApp } from '@/contexts/AppContext';

// Motion and visual design components
import AnimatedBackground from '@/components/motion/AnimatedBackground';
import ScrollReveal from '@/components/motion/ScrollReveal';
import TypewriterText from '@/components/motion/TypewriterText';
import CountUp from '@/components/motion/CountUp';
import KnowledgeGraph from '@/components/motion/KnowledgeGraph';
import LogoReveal from '@/components/motion/LogoReveal';
import InteractiveProductDemo from '@/components/landing/InteractiveProductDemo';
import {
  DocumentIllustration,
  VideoTimelineIllustration,
} from '@/components/illustrations/FeatureIllustrations';

// Existing operational sections
import { LandingNavbar } from '@/components/landing/LandingNavbar';
import { PricingSection } from '@/components/landing/PricingSection';
import { FAQSection } from '@/components/landing/FAQSection';
import { LandingFooter } from '@/components/landing/LandingFooter';

const MotionDiv = motion.div as any;

export default function LandingPage() {
  const router = useRouter();
  const { isAuthenticated } = useApp();

  const handleGetStarted = () => {
    if (isAuthenticated) {
      router.push('/dashboard');
    } else {
      router.push('/auth/signup');
    }
  };

  const steps = [
    {
      step: '01',
      icon: UploadCloud,
      title: 'Multimodal Ingest',
      desc: 'Drag & drop academic PDFs, paste YouTube lecture URLs, or import code scripts into your isolated workspace.',
    },
    {
      step: '02',
      icon: Database,
      title: 'Local Hybrid Indexing',
      desc: 'Whisper transcribes speech timestamps while dense embeddings and BM25 sparse vectors populate local Qdrant memory.',
    },
    {
      step: '03',
      icon: MessageSquareText,
      title: 'Contextual Reranking',
      desc: 'Top semantic chunks pass through cross-encoder rerankers, ensuring answers cite verifiable source paragraphs.',
    },
    {
      step: '04',
      icon: Layers,
      title: 'Spaced Memory & Study',
      desc: 'Convert parsed lectures into 5-Box Leitner spaced-repetition cards and adaptive mastery test sessions.',
    },
  ];

  const useCases = [
    {
      icon: Microscope,
      badge: 'Academic Researchers',
      title: 'Literature Reviews in Minutes',
      desc: 'Index complex mathematical papers and ask multi-hop questions. Every response highlights exact chunk spans and similarity scores.',
      accent: 'border-indigo-500/30 bg-indigo-950/20 text-indigo-300',
    },
    {
      icon: GraduationCap,
      badge: 'STEM Students',
      title: 'Turn Lectures into Active Recall',
      desc: 'Convert 2-hour recorded university lectures into structured summaries with instant Leitner spaced repetition flashcards.',
      accent: 'border-violet-500/30 bg-violet-950/20 text-violet-300',
    },
    {
      icon: Terminal,
      badge: 'Software Engineers',
      title: 'Local Code Audits & Debugging',
      desc: 'Inspect Python, TypeScript, and Rust files side-by-side using the embedded Monaco IDE with automated security analysis.',
      accent: 'border-emerald-500/30 bg-emerald-950/20 text-emerald-300',
    },
  ];

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 font-sans selection:bg-violet-600 selection:text-white overflow-x-hidden">
      <LandingNavbar />

      {/* ========================================================================= */}
      {/* 1. HERO SECTION (Dark Editorial Atmosphere with Animated Vector Grid)      */}
      {/* ========================================================================= */}
      <section className="relative min-h-[92vh] pt-32 pb-20 flex flex-col justify-center overflow-hidden border-b border-slate-800/80">
        <AnimatedBackground className="opacity-75" />

        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 relative z-10 w-full">
          <div className="grid lg:grid-cols-12 gap-12 lg:gap-8 items-center">
            {/* Left Headline Column */}
            <div className="lg:col-span-7 space-y-7">
              {/* Badge & Logo */}
              <div className="space-y-4">
                <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-slate-900/90 border border-violet-500/30 text-violet-300 text-xs font-mono font-semibold backdrop-blur-md shadow-inner">
                  <Sparkles className="w-3.5 h-3.5 text-violet-400" />
                  <span>DMRSCE 2.4 · Deep Multimodal Engine</span>
                </div>

                <div>
                  <LogoReveal size="md" />
                </div>
              </div>

              {/* Main Editorial Headline with Typewriter */}
              <h1 className="text-4xl sm:text-6xl font-extrabold tracking-tight text-white leading-[1.08]">
                Intelligent Search for Your{' '}
                <span className="block text-transparent bg-clip-text bg-gradient-to-r from-violet-400 via-indigo-300 to-emerald-400 mt-2">
                  <TypewriterText
                    words={[
                      'Research Papers.',
                      'YouTube Lectures.',
                      'Code Repositories.',
                      'Audio Transcripts.',
                      'Knowledge Base.',
                    ]}
                  />
                </span>
              </h1>

              <p className="text-base sm:text-lg text-slate-400 max-w-xl leading-relaxed">
                A local-first multimodal intelligence engine. Chat with dense academic PDFs, transcribe lectures with Whisper, and master complex concepts with Leitner spaced repetition.
              </p>

              {/* CTAs */}
              <div className="flex flex-col sm:flex-row gap-4 pt-2">
                <button
                  onClick={handleGetStarted}
                  className="px-7 py-4 bg-gradient-to-r from-violet-600 via-indigo-600 to-violet-700 hover:from-violet-500 hover:to-indigo-500 text-white font-bold rounded-2xl shadow-xl shadow-violet-600/25 hover:shadow-violet-600/40 transition-all hover:-translate-y-0.5 flex items-center justify-center gap-2.5 group cursor-pointer"
                >
                  <span>{isAuthenticated ? 'Open Workspace' : 'Launch Free Engine'}</span>
                  <ArrowRight className="w-4 h-4 group-hover:translate-x-1 transition-transform" />
                </button>
                <a
                  href="#demo"
                  className="px-7 py-4 bg-slate-900/80 hover:bg-slate-800/90 border border-slate-700/80 hover:border-violet-500/50 text-slate-200 font-semibold rounded-2xl transition-all flex items-center justify-center gap-2 backdrop-blur-sm"
                >
                  <PlayCircle className="w-4 h-4 text-violet-400" />
                  <span>Try Interactive Pipeline</span>
                </a>
              </div>

              {/* Verified Trust Badges */}
              <div className="flex flex-wrap items-center gap-6 pt-4 text-xs font-mono text-slate-400">
                <span className="flex items-center gap-1.5">
                  <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                  Verifiable RAG Citations
                </span>
                <span className="flex items-center gap-1.5">
                  <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                  Local Whisper STT &amp; TTS
                </span>
                <span className="flex items-center gap-1.5">
                  <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                  Zero External Cloud Data Leak
                </span>
              </div>
            </div>

            {/* Right Interactive Knowledge Canvas */}
            <div className="lg:col-span-5 relative">
              <div className="w-full aspect-square max-w-[500px] mx-auto rounded-3xl bg-slate-900/60 border border-slate-800 shadow-2xl relative p-2 overflow-hidden backdrop-blur-md">
                <div className="absolute top-4 left-4 z-20 flex items-center gap-2 px-3 py-1 rounded-full bg-slate-950/80 border border-slate-800 text-[11px] font-mono text-slate-300">
                  <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
                  Live Retrieval Graph
                </div>
                <KnowledgeGraph className="w-full h-full rounded-2xl" />
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* ========================================================================= */}
      {/* 2. STATS & ARCHITECTURE STRIP (CountUp Numbers)                            */}
      {/* ========================================================================= */}
      <section className="py-12 bg-slate-900/50 border-b border-slate-800/80">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="grid grid-cols-2 md:grid-cols-4 gap-8 text-center">
            <div className="space-y-1">
              <p className="text-3xl sm:text-4xl font-extrabold text-white font-mono">
                <CountUp end={98} suffix=".4%" />
              </p>
              <p className="text-xs font-mono uppercase tracking-wider text-violet-400">
                Retrieval Precision
              </p>
            </div>
            <div className="space-y-1">
              <p className="text-3xl sm:text-4xl font-extrabold text-white font-mono">
                <CountUp end={100} suffix="%" />
              </p>
              <p className="text-xs font-mono uppercase tracking-wider text-emerald-400">
                Local Data Privacy
              </p>
            </div>
            <div className="space-y-1">
              <p className="text-3xl sm:text-4xl font-extrabold text-white font-mono">
                &lt;<CountUp end={2} suffix="s" />
              </p>
              <p className="text-xs font-mono uppercase tracking-wider text-indigo-400">
                Synthesis Latency
              </p>
            </div>
            <div className="space-y-1">
              <p className="text-3xl sm:text-4xl font-extrabold text-white font-mono">
                <CountUp end={5} suffix="-Box" />
              </p>
              <p className="text-xs font-mono uppercase tracking-wider text-violet-300">
                Leitner Retention
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* ========================================================================= */}
      {/* 3. CORE CAPABILITIES (Non-Uniform Editorial Layout)                        */}
      {/* ========================================================================= */}
      <section id="features" className="py-28 relative">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          {/* Section Heading */}
          <ScrollReveal variant="fadeUp" className="max-w-3xl mb-16 space-y-3">
            <span className="text-xs font-mono font-bold tracking-wider uppercase text-violet-400 block">
              Engine Modules
            </span>
            <h2 className="text-3xl sm:text-5xl font-extrabold text-white tracking-tight">
              Multimodal Processing, Grounded by Architecture.
            </h2>
            <p className="text-slate-400 text-base sm:text-lg">
              Each capability operates as an isolated worker with strict chunk verification. No generic hallucinations.
            </p>
          </ScrollReveal>

          {/* Asymmetric Feature Block 1: PDF Document RAG */}
          <div className="grid lg:grid-cols-12 gap-8 items-center mb-20">
            <ScrollReveal variant="fadeUp" className="lg:col-span-6 space-y-5">
              <div className="w-10 h-10 rounded-xl bg-indigo-500/10 border border-indigo-500/20 text-indigo-400 flex items-center justify-center">
                <FileText className="w-5 h-5" />
              </div>
              <h3 className="text-2xl sm:text-3xl font-bold text-white">
                Deep PDF Document Intelligence
              </h3>
              <p className="text-slate-400 leading-relaxed">
                Ingest technical whitepapers, legal contracts, or textbooks up to 50MB. DMRSCE splits paragraphs into token-balanced chunks and indexes them with dense contextual embeddings.
              </p>
              <ul className="space-y-2.5 text-sm text-slate-300">
                <li className="flex items-center gap-2">
                  <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                  Exact chunk paragraph citations with match confidence
                </li>
                <li className="flex items-center gap-2">
                  <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                  Preserves mathematical LaTeX formulas and structural tables
                </li>
              </ul>
            </ScrollReveal>
            <div className="lg:col-span-6">
              <DocumentIllustration />
            </div>
          </div>

          {/* Asymmetric Feature Block 2: YouTube Video Processing */}
          <div className="grid lg:grid-cols-12 gap-8 items-center mb-20">
            <div className="lg:col-span-6 order-2 lg:order-1">
              <VideoTimelineIllustration />
            </div>
            <ScrollReveal variant="fadeUp" className="lg:col-span-6 space-y-5 order-1 lg:order-2">
              <div className="w-10 h-10 rounded-xl bg-rose-500/10 border border-rose-500/20 text-rose-400 flex items-center justify-center">
                <Video className="w-5 h-5" />
              </div>
              <h3 className="text-2xl sm:text-3xl font-bold text-white">
                Timestamped Video Lecture Analysis
              </h3>
              <p className="text-slate-400 leading-relaxed">
                Paste any YouTube URL. Whisper automatically converts speech into timestamp-synchronized sentences, allowing you to search spoken topics and jump directly to critical explanations.
              </p>
              <ul className="space-y-2.5 text-sm text-slate-300">
                <li className="flex items-center gap-2">
                  <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                  Jump-to-timestamp playback sync
                </li>
                <li className="flex items-center gap-2">
                  <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                  Executive, Conceptual, and Detailed multi-level summaries
                </li>
              </ul>
            </ScrollReveal>
          </div>

          {/* Three Compact Feature Cards */}
          <div className="grid md:grid-cols-3 gap-6 pt-4">
            <ScrollReveal variant="fadeUp" delay={0.1} className="p-7 rounded-3xl bg-slate-900/60 border border-slate-800 space-y-4">
              <div className="w-10 h-10 rounded-xl bg-violet-500/10 border border-violet-500/20 text-violet-400 flex items-center justify-center">
                <BookOpen className="w-5 h-5" />
              </div>
              <h4 className="text-xl font-bold text-white">Leitner Study Engine</h4>
              <p className="text-sm text-slate-400 leading-relaxed">
                Generate 5-box spaced repetition decks from document notes to guarantee long-term retention.
              </p>
            </ScrollReveal>

            <ScrollReveal variant="fadeUp" delay={0.2} className="p-7 rounded-3xl bg-slate-900/60 border border-slate-800 space-y-4">
              <div className="w-10 h-10 rounded-xl bg-emerald-500/10 border border-emerald-500/20 text-emerald-400 flex items-center justify-center">
                <Code2 className="w-5 h-5" />
              </div>
              <h4 className="text-xl font-bold text-white">Monaco Code Studio</h4>
              <p className="text-sm text-slate-400 leading-relaxed">
                Review algorithms in TypeScript, Python, and C++ with inline bug scoring and suggested patches.
              </p>
            </ScrollReveal>

            <ScrollReveal variant="fadeUp" delay={0.3} className="p-7 rounded-3xl bg-slate-900/60 border border-slate-800 space-y-4">
              <div className="w-10 h-10 rounded-xl bg-blue-500/10 border border-blue-500/20 text-blue-400 flex items-center justify-center">
                <Mic className="w-5 h-5" />
              </div>
              <h4 className="text-xl font-bold text-white">Voice Input &amp; TTS</h4>
              <p className="text-sm text-slate-400 leading-relaxed">
                Speak queries naturally via browser microphone and listen to synthesized audio responses.
              </p>
            </ScrollReveal>
          </div>
        </div>
      </section>

      {/* ========================================================================= */}
      {/* 4. INTERACTIVE SIMULATION DEMO                                             */}
      {/* ========================================================================= */}
      <section id="demo" className="py-24 bg-slate-900/40 border-y border-slate-800/80">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <ScrollReveal variant="fadeUp" className="text-center max-w-3xl mx-auto mb-14 space-y-3">
            <span className="text-xs font-mono font-bold tracking-wider uppercase text-emerald-400 block">
              Live Pipeline Preview
            </span>
            <h2 className="text-3xl sm:text-4xl font-extrabold text-white">
              Try the DMRSCE Synthesis Pipeline
            </h2>
            <p className="text-slate-400 text-sm sm:text-base">
              Observe how raw inputs are parsed, vectorized in Qdrant, and converted into grounded answers.
            </p>
          </ScrollReveal>

          <InteractiveProductDemo />
        </div>
      </section>

      {/* ========================================================================= */}
      {/* 5. HOW IT WORKS (Sticky Progress Storytelling)                             */}
      {/* ========================================================================= */}
      <section id="how-it-works" className="py-28 relative">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="grid lg:grid-cols-12 gap-12 items-start">
            {/* Sticky Left Pillar */}
            <div className="lg:col-span-5 lg:sticky lg:top-32 space-y-5">
              <span className="text-xs font-mono font-bold tracking-wider uppercase text-violet-400 block">
                Execution Pipeline
              </span>
              <h2 className="text-3xl sm:text-4xl font-extrabold text-white leading-tight">
                From Raw File to Verifiable Grounded Insight.
              </h2>
              <p className="text-slate-400 text-sm sm:text-base leading-relaxed">
                DMRSCE bypasses standard single-pass LLM prompts by decomposing source files into isolated vectors verified against cosine boundaries.
              </p>
              <div className="p-4 rounded-2xl bg-slate-900 border border-slate-800 text-xs font-mono text-slate-400 space-y-2">
                <div className="text-violet-300 font-semibold">Pipeline Architecture:</div>
                <div>FastAPI Backend · Qdrant Vector DB · Mistral LLM · Whisper</div>
              </div>
            </div>

            {/* Scrolling Right Pipeline Steps */}
            <div className="lg:col-span-7 space-y-6">
              {steps.map((s, idx) => {
                const Icon = s.icon;
                return (
                  <ScrollReveal
                    key={s.step}
                    variant="fadeUp"
                    delay={idx * 0.1}
                    className="p-8 rounded-3xl bg-slate-900/60 border border-slate-800 hover:border-violet-500/40 transition-all flex gap-6 items-start group"
                  >
                    <span className="text-2xl font-mono font-extrabold text-violet-500/60 group-hover:text-violet-400 transition-colors">
                      {s.step}
                    </span>
                    <div className="space-y-2">
                      <div className="flex items-center gap-2.5">
                        <Icon className="w-5 h-5 text-indigo-400" />
                        <h3 className="text-xl font-bold text-white">{s.title}</h3>
                      </div>
                      <p className="text-sm text-slate-400 leading-relaxed">{s.desc}</p>
                    </div>
                  </ScrollReveal>
                );
              })}
            </div>
          </div>
        </div>
      </section>

      {/* ========================================================================= */}
      {/* 6. USE CASES SECTION (Alternating Profiles)                               */}
      {/* ========================================================================= */}
      <section id="use-cases" className="py-24 bg-slate-900/30 border-y border-slate-800/80">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <ScrollReveal variant="fadeUp" className="text-center max-w-3xl mx-auto mb-16 space-y-3">
            <span className="text-xs font-mono font-bold tracking-wider uppercase text-violet-400 block">
              Applications
            </span>
            <h2 className="text-3xl sm:text-4xl font-extrabold text-white">
              Built for High-Stakes Intellectual Work
            </h2>
          </ScrollReveal>

          <div className="grid md:grid-cols-3 gap-8">
            {useCases.map((uc, i) => {
              const Icon = uc.icon;
              return (
                <ScrollReveal
                  key={i}
                  variant="fadeUp"
                  delay={i * 0.15}
                  className="p-8 rounded-3xl bg-slate-900/60 border border-slate-800 flex flex-col justify-between space-y-6"
                >
                  <div className="space-y-4">
                    <div className={`inline-flex items-center gap-2 px-3 py-1 rounded-full border text-xs font-mono font-semibold ${uc.accent}`}>
                      <Icon className="w-3.5 h-3.5" />
                      <span>{uc.badge}</span>
                    </div>
                    <h3 className="text-xl font-bold text-white">{uc.title}</h3>
                    <p className="text-sm text-slate-400 leading-relaxed">{uc.desc}</p>
                  </div>
                  <div className="pt-4 border-t border-slate-800 text-xs font-mono text-slate-400">
                    Target: Zero hallucination tolerances
                  </div>
                </ScrollReveal>
              );
            })}
          </div>
        </div>
      </section>

      {/* ========================================================================= */}
      {/* 7. SAAS PRICING (Interactive Tiers)                                        */}
      {/* ========================================================================= */}
      <div id="pricing">
        <PricingSection />
      </div>

      {/* ========================================================================= */}
      {/* 8. FREQUENTLY ASKED QUESTIONS                                              */}
      {/* ========================================================================= */}
      <div id="faq">
        <FAQSection />
      </div>

      {/* ========================================================================= */}
      {/* 9. BOTTOM CALL TO ACTION                                                  */}
      {/* ========================================================================= */}
      <section className="py-24 relative overflow-hidden bg-slate-950 border-t border-slate-800">
        <div className="absolute inset-0 bg-gradient-to-t from-violet-900/20 via-transparent to-transparent pointer-events-none" />

        <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 text-center relative z-10 space-y-8">
          <div className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full bg-violet-950/60 border border-violet-800/60 text-violet-300 text-xs font-mono">
            <Fingerprint className="w-4 h-4 text-violet-400" />
            <span>Open &amp; Ready for Deployment</span>
          </div>

          <h2 className="text-4xl sm:text-5xl font-extrabold text-white tracking-tight leading-tight">
            Elevate Your Research with Grounded Multimodal AI.
          </h2>

          <p className="text-slate-400 text-base sm:text-lg max-w-2xl mx-auto leading-relaxed">
            Start free on your local instance. Upload your first PDF whitepaper or YouTube lecture and experience verified chunk retrieval in seconds.
          </p>

          <div className="flex flex-col sm:flex-row items-center justify-center gap-4 pt-2">
            <button
              onClick={handleGetStarted}
              className="w-full sm:w-auto px-8 py-4 bg-gradient-to-r from-violet-600 via-indigo-600 to-violet-700 hover:from-violet-500 hover:to-indigo-500 text-white font-bold rounded-2xl shadow-xl shadow-violet-600/30 transition-all hover:-translate-y-0.5 flex items-center justify-center gap-2 cursor-pointer"
            >
              <span>Launch Research Workspace</span>
              <ArrowRight className="w-4 h-4" />
            </button>
            <Link
              href="/auth/login"
              className="w-full sm:w-auto px-8 py-4 bg-slate-900 hover:bg-slate-800 border border-slate-700 text-slate-300 font-semibold rounded-2xl transition-all text-center"
            >
              Sign In to Account
            </Link>
          </div>
        </div>
      </section>

      {/* Footer */}
      <LandingFooter />
    </div>
  );
}
