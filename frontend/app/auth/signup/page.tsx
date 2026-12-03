'use client';

import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import Link from 'next/link';
import { authService } from '@/services/auth';
import { useApp } from '@/contexts/AppContext';
import AnimatedBackground from '@/components/motion/AnimatedBackground';
import {
  ShieldCheck,
  CheckCircle2,
  ArrowLeft,
  Sparkles,
  Database,
  Cpu,
  Lock,
  UserCheck,
  Mail,
} from 'lucide-react';

export default function ContactAdministrationPage() {
  const router = useRouter();
  const { isAuthenticated, initializeAuth } = useApp();
  const [isChecking, setIsChecking] = useState(true);

  useEffect(() => {
    initializeAuth();
    const token = authService.getToken();
    if (token && isAuthenticated) {
      router.replace('/dashboard');
    } else {
      setIsChecking(false);
    }
  }, [router, isAuthenticated, initializeAuth]);

  if (isChecking) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-50">
        <div className="animate-spin rounded-full h-10 w-10 border-b-2 border-indigo-600" />
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-50 flex flex-col lg:flex-row">
      {/* Left Brand Showcase */}
      <div className="hidden lg:flex lg:w-1/2 bg-slate-900 text-white p-12 flex-col justify-between relative overflow-hidden">
        <AnimatedBackground className="opacity-65" />
        <div className="absolute -top-24 -right-24 w-96 h-96 bg-indigo-600/25 rounded-full blur-3xl pointer-events-none" />
        <div className="absolute -bottom-24 -left-24 w-96 h-96 bg-teal-500/20 rounded-full blur-3xl pointer-events-none" />

        <div className="relative z-10 flex items-center justify-between">
          <Link
            href="/"
            className="inline-flex items-center bg-white rounded-xl px-3.5 py-2 shadow-sm hover:opacity-95 transition-opacity"
          >
            <img
              src="/dmrsce-logo.png"
              alt="DMRSCE"
              className="h-8 w-auto object-contain"
            />
          </Link>
          <Link
            href="/"
            className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-300 hover:text-white transition-colors px-3 py-1.5 rounded-lg hover:bg-white/10"
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            Back to Home
          </Link>
        </div>

        <div className="relative z-10 space-y-6 max-w-lg my-auto py-8">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-teal-500/15 border border-teal-400/30 text-teal-300 text-xs font-semibold">
            <ShieldCheck className="w-4 h-4" />
            Managed Research Workspace
          </div>

          <h2 className="text-4xl font-bold leading-tight tracking-tight">
            Turn documents, lectures, and code into mastery.
          </h2>

          <ul className="space-y-3 text-sm text-slate-300">
            {[
              'Index PDF papers with verifiable RAG chunk citations',
              'Transcribe & summarize YouTube lectures in seconds',
              'Study with Leitner flashcards and adaptive quizzes',
              'Analyze code snippets with side-by-side AI review chat',
            ].map((item) => (
              <li key={item} className="flex items-center gap-2.5">
                <CheckCircle2 className="w-4 h-4 text-teal-400 flex-shrink-0" />
                <span>{item}</span>
              </li>
            ))}
          </ul>

          <div className="mt-6 p-4 rounded-2xl bg-slate-800/70 border border-slate-700/70 backdrop-blur-md space-y-3">
            <div className="flex items-center justify-between text-xs">
              <span className="inline-flex items-center gap-1.5 font-semibold text-indigo-300">
                <Sparkles className="w-3.5 h-3.5" />
                Administrator-Provisioned Access
              </span>
              <span className="inline-flex items-center gap-1.5 text-[11px] font-mono text-emerald-400">
                <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse" />
                Protected
              </span>
            </div>
            <div className="grid grid-cols-3 gap-2.5 text-[11px]">
              <div className="p-2.5 rounded-xl bg-slate-900/70 border border-slate-700/60">
                <Database className="w-3.5 h-3.5 text-indigo-400 mb-1" />
                <p className="font-semibold text-slate-200">Qdrant RAG</p>
                <p className="text-slate-400">Hybrid search</p>
              </div>
              <div className="p-2.5 rounded-xl bg-slate-900/70 border border-slate-700/60">
                <Cpu className="w-3.5 h-3.5 text-violet-400 mb-1" />
                <p className="font-semibold text-slate-200">Local LLM</p>
                <p className="text-slate-400">Zero data leak</p>
              </div>
              <div className="p-2.5 rounded-xl bg-slate-900/70 border border-slate-700/60">
                <Lock className="w-3.5 h-3.5 text-teal-400 mb-1" />
                <p className="font-semibold text-slate-200">Private Auth</p>
                <p className="text-slate-400">JWT isolated</p>
              </div>
            </div>
          </div>
        </div>

        <div className="relative z-10 flex items-center justify-between text-xs text-slate-400 border-t border-slate-800/80 pt-5">
          <span>Admin-managed accounts &middot; Local inference</span>
          <span className="font-mono text-slate-500">DMRSCE v2.4</span>
        </div>
      </div>

      {/* Right Notice Panel */}
      <div className="flex-1 flex items-center justify-center p-6 sm:p-10 bg-gradient-to-br from-slate-50 via-white to-indigo-50/40">
        <div className="w-full max-w-md">
          <div className="mb-6 lg:hidden flex items-center justify-between">
            <Link href="/" className="flex items-center">
              <img
                src="/dmrsce-logo.png"
                alt="DMRSCE"
                className="h-8 w-auto object-contain"
              />
            </Link>
            <Link href="/" className="text-xs font-semibold text-slate-500 hover:text-indigo-600">
              &larr; Home
            </Link>
          </div>

          <div className="bg-white rounded-3xl shadow-xl shadow-slate-200/70 p-8 border border-slate-200/80 space-y-6">
            <div>
              <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-amber-50 border border-amber-200 text-amber-700 text-[11px] font-semibold mb-3">
                <Lock className="w-3 h-3" />
                Invitation / Admin Only
              </span>
              <h1 className="text-2xl font-bold text-slate-900 mb-2">
                Contact Administration for an Account
              </h1>
              <p className="text-sm text-slate-600 leading-relaxed">
                Public self-registration is disabled for this workspace. New user accounts are created and managed directly by the system administrator.
              </p>
            </div>

            <div className="rounded-2xl bg-slate-50 border border-slate-200/80 p-4 space-y-3">
              <div className="flex items-start gap-3">
                <div className="w-9 h-9 rounded-xl bg-indigo-100 text-indigo-600 flex items-center justify-center flex-shrink-0">
                  <UserCheck className="w-4 h-4" />
                </div>
                <div>
                  <p className="text-sm font-semibold text-slate-900">
                    How to get access
                  </p>
                  <p className="text-xs text-slate-600 mt-0.5 leading-relaxed">
                    Reach out to your project or department administrator with your username and email to have your D-MRSCE credentials provisioned.
                  </p>
                </div>
              </div>

              <div className="flex items-center gap-2 pt-2 border-t border-slate-200/70 text-xs text-slate-500">
                <Mail className="w-3.5 h-3.5 text-indigo-500 flex-shrink-0" />
                <span>Already received credentials from administration? Sign in below.</span>
              </div>
            </div>

            <div className="space-y-3">
              <Link
                href="/auth/login"
                className="w-full py-3 px-4 bg-gradient-to-r from-indigo-600 to-violet-600 hover:from-indigo-700 hover:to-violet-700 text-white font-semibold rounded-xl shadow-sm hover:shadow-md transition-all flex items-center justify-center text-sm"
              >
                Go to Sign In
              </Link>
              <Link
                href="/"
                className="w-full py-2.5 px-4 bg-white border border-slate-200 hover:border-indigo-200 hover:bg-slate-50 text-slate-700 font-medium rounded-xl transition-all flex items-center justify-center text-sm"
              >
                Return to Home
              </Link>
            </div>
          </div>

          <p className="mt-5 text-center text-xs text-slate-400">
            Local JWT session &middot; Your documents never leave your infrastructure
          </p>
        </div>
      </div>
    </div>
  );
}
