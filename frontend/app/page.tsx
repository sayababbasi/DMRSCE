'use client';

import { motion } from 'framer-motion';
import {
  ArrowRight,
  FileText,
  Video,
  Brain,
  Zap,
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
} from 'lucide-react';
import { useRouter } from 'next/navigation';
import { useApp } from '@/contexts/AppContext';
import { LandingNavbar } from '@/components/landing/LandingNavbar';
import { HeroProductPreview } from '@/components/landing/HeroProductPreview';
import InteractiveProductDemo from '@/components/landing/InteractiveProductDemo';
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
      router.push('/auth/login');
    }
  };

  const features = [
    {
      icon: FileText,
      color: 'text-teal-600',
      bg: 'bg-teal-50',
      border: 'hover:border-teal-200 hover:shadow-teal-100/60',
      title: 'PDF Document Intelligence',
      desc: 'Upload academic papers up to 50MB and ask grounded questions. Get precise chunk citations and expandable source snippets.',
    },
    {
      icon: Video,
      color: 'text-rose-600',
      bg: 'bg-rose-50',
      border: 'hover:border-rose-200 hover:shadow-rose-100/60',
      title: 'YouTube Video Analysis',
      desc: 'Paste any lecture URL. Whisper transcribes audio into timestamped segments for Q&A and Short, Medium, or Detailed summaries.',
    },
    {
      icon: Shield,
      color: 'text-indigo-600',
      bg: 'bg-indigo-50',
      border: 'hover:border-indigo-200 hover:shadow-indigo-100/60',
      title: '100% Local Privacy',
      desc: 'Powered by local Mistral/Llama runners, local embeddings, and Qdrant. Sensitive research data stays inside your infrastructure.',
    },
    {
      icon: BookOpen,
      color: 'text-violet-600',
      bg: 'bg-violet-50',
      border: 'hover:border-violet-200 hover:shadow-violet-100/60',
      title: 'Flashcards & Adaptive Quizzes',
      desc: 'Generate Leitner spaced-repetition flashcards (Boxes 1–5) and difficulty-adaptive quizzes directly from your PDFs and videos.',
    },
    {
      icon: Code2,
      color: 'text-amber-600',
      bg: 'bg-amber-50',
      border: 'hover:border-amber-200 hover:shadow-amber-100/60',
      title: 'AI Code Review Studio',
      desc: 'Paste snippets into the built-in Monaco editor for structured bug detection, quality scoring, fixed code suggestions, and follow-up chat.',
    },
    {
      icon: Mic,
      color: 'text-emerald-600',
      bg: 'bg-emerald-50',
      border: 'hover:border-emerald-200 hover:shadow-emerald-100/60',
      title: 'Multilingual Voice STT & TTS',
      desc: 'Speak questions via microphone transcription and listen to AI answers or summaries with automatic language detection.',
    },
  ];

  const useCases = [
    {
      icon: Microscope,
      badge: 'Researchers',
      title: 'Literature Reviews in Minutes',
      desc: 'Index dense PDF papers, cross-check methodologies with hybrid retrieval, and verify every AI claim against exact document chunks.',
      accent: 'text-indigo-600 bg-indigo-50 border-indigo-100',
    },
    {
      icon: GraduationCap,
      badge: 'Students',
      title: 'Lectures to Active Recall',
      desc: 'Turn 2-hour YouTube lectures into structured summaries, then generate Leitner flashcards and adaptive quizzes before exams.',
      accent: 'text-teal-600 bg-teal-50 border-teal-100',
    },
    {
      icon: Terminal,
      badge: 'Developers',
      title: 'Instant Local Code Audits',
      desc: 'Run multi-language code reviews in Python, TypeScript, C++, Rust, or SQL with side-by-side conversational debugging.',
      accent: 'text-rose-600 bg-rose-50 border-rose-100',
    },
    {
      icon: PlayCircle,
      badge: 'Analysts',
      title: 'Timestamped Media Intelligence',
      desc: 'Search spoken transcripts with confidence scores, jump straight to key moments, and export clean text summaries.',
      accent: 'text-amber-600 bg-amber-50 border-amber-100',
    },
  ];

  const steps = [
    {
      step: '01',
      icon: UploadCloud,
      title: 'Add Your Sources',
      desc: 'Upload PDFs, paste a YouTube lecture link, or write code inside the review editor.',
    },
    {
      step: '02',
      icon: Database,
      title: 'Local Vector Indexing',
      desc: 'Content is parsed, transcribed, chunked, embedded, and indexed into Qdrant locally.',
    },
    {
      step: '03',
      icon: MessageSquareText,
      title: 'Grounded Multimodal Chat',
      desc: 'Ask text or voice questions and get answers backed by verifiable source snippets.',
    },
    {
      step: '04',
      icon: Layers,
      title: 'Summarize & Master',
      desc: 'Export Short/Medium/Detailed summaries, practice flashcards, and pass adaptive quizzes.',
    },
  ];

  return (
    <div className="min-h-screen bg-slate-50 font-sans text-slate-900 overflow-x-hidden">
      <LandingNavbar />

      {/* Hero Section */}
      <section className="relative pt-32 pb-20 lg:pt-40 lg:pb-28 overflow-hidden">
        <div className="absolute top-0 inset-x-0 h-[760px] bg-gradient-to-b from-indigo-50/70 via-white/40 to-transparent -z-10" />
        <div className="absolute -top-24 right-[-6%] w-[520px] h-[520px] bg-rose-200/35 rounded-full blur-[90px] -z-10" />
        <div className="absolute bottom-[5%] left-[-6%] w-[440px] h-[440px] bg-teal-200/35 rounded-full blur-[90px] -z-10" />

        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 relative z-10">
          <div className="grid lg:grid-cols-12 gap-12 lg:gap-10 items-center">
            <MotionDiv
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.55 }}
              className="lg:col-span-6"
            >
              <div className="inline-flex items-center gap-2 bg-indigo-50 border border-indigo-100 rounded-full px-4 py-1.5 shadow-sm text-xs sm:text-sm font-semibold text-indigo-700 mb-6">
                <Zap className="w-4 h-4 text-indigo-600" />
                <span>Next-Gen Local Multimodal Research Workspace</span>
              </div>

              <h1 className="text-4xl sm:text-5xl lg:text-6xl font-extrabold tracking-tight text-slate-900 mb-6 leading-[1.08]">
                Your Second{' '}
                <span className="text-transparent bg-clip-text bg-gradient-to-r from-indigo-600 via-violet-600 to-rose-500">
                  Super Brain
                </span>{' '}
                for Research &amp; Study
              </h1>

              <p className="text-lg sm:text-xl text-slate-600 mb-8 leading-relaxed max-w-xl">
                Unlock insights in seconds. Chat with PDFs and YouTube lectures, generate multi-depth summaries, review code, and master topics with spaced repetition &mdash; powered by local LLMs.
              </p>

              <div className="flex flex-col sm:flex-row gap-3.5 mb-8">
                <button
                  onClick={handleGetStarted}
                  className="px-7 py-4 bg-gradient-to-r from-indigo-600 to-violet-600 hover:from-indigo-700 hover:to-violet-700 text-white font-bold rounded-xl hover:shadow-lg hover:shadow-indigo-200 transition-all hover:-translate-y-0.5 flex items-center justify-center gap-2 group"
                >
                  {isAuthenticated ? 'Open Dashboard' : 'Start Researching'}
                  <ArrowRight className="w-5 h-5 group-hover:translate-x-1 transition-transform" />
                </button>
                <a
                  href="#pricing"
                  className="px-7 py-4 bg-white border border-slate-200 hover:border-indigo-200 hover:bg-slate-50 text-slate-700 font-semibold rounded-xl transition-all flex items-center justify-center"
                >
                  View Plans &amp; Features
                </a>
              </div>

              <div className="flex flex-wrap items-center gap-x-6 gap-y-2 text-xs sm:text-sm text-slate-500 font-medium">
                <span className="inline-flex items-center gap-1.5">
                  <CheckCircle2 className="w-4 h-4 text-teal-600" />
                  Verifiable RAG Citations
                </span>
                <span className="inline-flex items-center gap-1.5">
                  <CheckCircle2 className="w-4 h-4 text-teal-600" />
                  Whisper Audio &amp; TTS
                </span>
                <span className="inline-flex items-center gap-1.5">
                  <CheckCircle2 className="w-4 h-4 text-teal-600" />
                  100% Local Privacy
                </span>
              </div>
            </MotionDiv>

            <MotionDiv
              initial={{ opacity: 0, scale: 0.96 }}
              animate={{ opacity: 1, scale: 1 }}
              transition={{ duration: 0.65, delay: 0.1 }}
              className="lg:col-span-6"
            >
              <HeroProductPreview />
            </MotionDiv>
          </div>
        </div>
      </section>

      {/* Capabilities Strip */}
      <section className="py-10 bg-white border-y border-slate-200/80">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="grid grid-cols-2 md:grid-cols-4 gap-6 text-center">
            {[
              { label: 'Retrieval Pipeline', value: 'Hybrid + Rerank' },
              { label: 'Speech Engine', value: 'Whisper + TTS' },
              { label: 'Study Retention', value: 'Leitner 5-Box' },
              { label: 'Data Residency', value: 'Local First' },
            ].map((item) => (
              <div key={item.label} className="space-y-1">
                <p className="text-lg sm:text-xl font-extrabold text-slate-900">{item.value}</p>
                <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                  {item.label}
                </p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Features Grid */}
      <section id="features" className="py-24 bg-white">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center max-w-3xl mx-auto mb-16">
            <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-indigo-50 border border-indigo-100 text-indigo-600 text-xs font-bold uppercase tracking-wider mb-4">
              Core Capabilities
            </span>
            <h2 className="text-3xl sm:text-4xl font-bold text-slate-900 mb-4">
              Future-Proof Research &amp; Learning Suite
            </h2>
            <p className="text-lg text-slate-600">
              Everything you need to ingest, query, summarize, and master documents, lectures, and code in one unified workspace.
            </p>
          </div>

          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-7">
            {features.map((feature, idx) => (
              <MotionDiv
                key={feature.title}
                initial={{ opacity: 0, y: 16 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ duration: 0.4, delay: idx * 0.05 }}
                whileHover={{ y: -4 }}
                className={`p-7 rounded-2xl bg-white border border-slate-200/80 shadow-sm hover:shadow-xl transition-all duration-300 ${feature.border}`}
              >
                <div className={`w-13 h-13 w-12 h-12 ${feature.bg} rounded-xl flex items-center justify-center mb-5`}>
                  <feature.icon className={`w-6 h-6 ${feature.color}`} />
                </div>
                <h3 className="text-lg font-bold text-slate-900 mb-2.5">{feature.title}</h3>
                <p className="text-sm text-slate-600 leading-relaxed">{feature.desc}</p>
              </MotionDiv>
            ))}
          </div>
        </div>
      </section>

      {/* Use Cases Section */}
      <section id="use-cases" className="py-24 bg-slate-50 border-t border-slate-200/70">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex flex-col lg:flex-row lg:items-end justify-between mb-14 gap-4">
            <div className="max-w-2xl">
              <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-rose-50 border border-rose-100 text-rose-600 text-xs font-bold uppercase tracking-wider mb-4">
                Built for Real Workflows
              </span>
              <h2 className="text-3xl sm:text-4xl font-bold text-slate-900 mb-3">
                Tailored for Researchers, Students &amp; Engineers
              </h2>
              <p className="text-slate-600 text-lg">
                Whether dissecting an IEEE paper, reviewing a recorded seminar, or auditing code, D-MRSCE adapts to your workflow.
              </p>
            </div>
          </div>

          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-6">
            {useCases.map((uc) => {
              const Icon = uc.icon;
              return (
                <div
                  key={uc.title}
                  className="bg-white rounded-2xl p-6 border border-slate-200/80 shadow-sm hover:shadow-md transition-all flex flex-col justify-between"
                >
                  <div>
                    <div className="flex items-center justify-between mb-4">
                      <span className={`px-3 py-1 rounded-full text-xs font-bold border ${uc.accent}`}>
                        {uc.badge}
                      </span>
                      <Icon className="w-5 h-5 text-slate-400" />
                    </div>
                    <h3 className="text-lg font-bold text-slate-900 mb-2">{uc.title}</h3>
                    <p className="text-sm text-slate-600 leading-relaxed">{uc.desc}</p>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* How It Works */}
      <section id="how-it-works" className="py-24 bg-white border-t border-slate-200/70">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center max-w-2xl mx-auto mb-16">
            <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-teal-50 border border-teal-100 text-teal-700 text-xs font-bold uppercase tracking-wider mb-4">
              How It Works
            </span>
            <h2 className="text-3xl sm:text-4xl font-bold text-slate-900 mb-4">
              From Raw Content to Verified Mastery
            </h2>
            <p className="text-slate-600 text-lg">
              Four streamlined stages transform unstructured documents and videos into actionable knowledge.
            </p>
          </div>

          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-6">
            {steps.map((s) => {
              const Icon = s.icon;
              return (
                <div
                  key={s.step}
                  className="relative p-6 rounded-2xl bg-slate-50 border border-slate-200/80 hover:border-indigo-200 hover:bg-white hover:shadow-lg transition-all"
                >
                  <div className="flex items-center justify-between mb-5">
                    <div className="w-11 h-11 rounded-xl bg-indigo-600 text-white flex items-center justify-center shadow-md shadow-indigo-200">
                      <Icon className="w-5 h-5" />
                    </div>
                    <span className="text-2xl font-extrabold text-slate-200">{s.step}</span>
                  </div>
                  <h3 className="text-base font-bold text-slate-900 mb-2">{s.title}</h3>
                  <p className="text-sm text-slate-600 leading-relaxed">{s.desc}</p>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* Interactive Pipeline Simulator */}
      <section id="demo" className="py-24 bg-slate-50 border-t border-slate-200/70">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center max-w-2xl mx-auto mb-12">
            <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-indigo-50 border border-indigo-100 text-indigo-600 text-xs font-bold uppercase tracking-wider mb-4">
              Interactive Pipeline
            </span>
            <h2 className="text-3xl sm:text-4xl font-bold text-slate-900 mb-3">
              See the RAG Engine in Action
            </h2>
            <p className="text-slate-600 text-lg">
              Step through document chunking, Qdrant vector retrieval, grounded LLM synthesis, and study outputs.
            </p>
          </div>
          <InteractiveProductDemo />
        </div>
      </section>

      {/* Pricing & Plan Comparison */}
      <PricingSection />

      {/* FAQ */}
      <FAQSection />

      {/* Final CTA */}
      <section className="py-20 bg-gradient-to-r from-indigo-600 via-violet-600 to-indigo-700 text-white">
        <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 text-center">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-white/15 border border-white/20 text-xs font-semibold mb-6">
            <Brain className="w-4 h-4" />
            Ready to elevate your research?
          </div>
          <h2 className="text-3xl sm:text-4xl font-bold mb-4">
            Launch Your Private AI Workspace Today
          </h2>
          <p className="text-indigo-100 text-lg mb-8 max-w-2xl mx-auto">
            Upload your first PDF or paste a YouTube lecture URL and experience grounded multimodal Q&amp;A in seconds.
          </p>
          <div className="flex flex-col sm:flex-row justify-center gap-4">
            <button
              onClick={handleGetStarted}
              className="px-8 py-4 bg-white text-indigo-700 hover:bg-indigo-50 font-bold rounded-xl shadow-xl transition-all hover:-translate-y-0.5 inline-flex items-center justify-center gap-2"
            >
              {isAuthenticated ? 'Go to Dashboard' : 'Get Started Free'}
              <ArrowRight className="w-5 h-5" />
            </button>
          </div>
        </div>
      </section>

      <LandingFooter />
    </div>
  );
}
