'use client';

import { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import Link from 'next/link';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { authService } from '@/services/auth';
import { useApp } from '@/contexts/AppContext';
import AnimatedBackground from '@/components/motion/AnimatedBackground';
import toast from 'react-hot-toast';
import {
  BookOpen,
  Sparkles,
  Video,
  ShieldCheck,
  Eye,
  EyeOff,
  ArrowLeft,
  Code2,
} from 'lucide-react';

export default function LoginPage() {
  const router = useRouter();
  const { setAuthenticated, setUser, initializeAuth } = useApp();
  const [formData, setFormData] = useState({ username: '', password: '' });
  const [showPassword, setShowPassword] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [isChecking, setIsChecking] = useState(true);

  useEffect(() => {
    initializeAuth();
    const checkAuth = () => {
      const token = authService.getToken();
      if (token) {
        router.replace('/dashboard');
      } else {
        setIsChecking(false);
      }
    };
    checkAuth();
  }, [router, initializeAuth]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsLoading(true);

    try {
      await authService.login(formData.username, formData.password);
      setAuthenticated(true);
      const userInfo = await authService.getCurrentUser();
      if (userInfo) {
        setUser(userInfo);
      } else {
        setUser({ username: formData.username, email: '' });
      }
      toast.success('Login successful!');
      router.push('/dashboard');
    } catch (error: any) {
      toast.error(error.message || 'Login failed');
    } finally {
      setIsLoading(false);
    }
  };

  if (isChecking) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-50">
        <div className="flex flex-col items-center gap-3">
          <div className="animate-spin rounded-full h-10 w-10 border-b-2 border-indigo-600" />
          <p className="text-xs font-medium text-slate-500">Checking session...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-50 flex flex-col lg:flex-row">
      {/* Left Brand Showcase */}
      <div className="hidden lg:flex lg:w-1/2 bg-slate-900 text-white p-12 flex-col justify-between relative overflow-hidden">
        <AnimatedBackground className="opacity-65" />
        <div className="absolute -top-24 -right-24 w-96 h-96 bg-indigo-600/25 rounded-full blur-3xl pointer-events-none" />
        <div className="absolute -bottom-24 -left-24 w-96 h-96 bg-rose-500/20 rounded-full blur-3xl pointer-events-none" />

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
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-indigo-500/15 border border-indigo-400/30 text-indigo-300 text-xs font-semibold">
            <ShieldCheck className="w-4 h-4" />
            Local-First Multimodal RAG Engine
          </div>
          <h2 className="text-4xl font-bold leading-tight tracking-tight">
            Welcome back to your intelligent research workspace.
          </h2>
          <p className="text-slate-300 text-base leading-relaxed">
            Sign in to access your indexed PDFs, YouTube transcripts, Leitner flashcards, adaptive quizzes, and AI code reviews.
          </p>

          <div className="grid grid-cols-2 gap-3 pt-2">
            {[
              { icon: BookOpen, label: 'PDF Q&A & Citations', color: 'text-teal-400' },
              { icon: Video, label: 'YouTube Intelligence', color: 'text-rose-400' },
              { icon: Sparkles, label: 'Flashcards & Quizzes', color: 'text-indigo-400' },
              { icon: Code2, label: 'AI Code Review', color: 'text-amber-400' },
            ].map((item) => (
              <div
                key={item.label}
                className="flex items-center gap-2.5 p-3 rounded-xl bg-slate-800/70 border border-slate-700/70 backdrop-blur-sm"
              >
                <item.icon className={`w-4 h-4 ${item.color} flex-shrink-0`} />
                <span className="text-xs font-medium text-slate-200">{item.label}</span>
              </div>
            ))}
          </div>
        </div>

        <div className="relative z-10 flex items-center justify-between text-xs text-slate-400 border-t border-slate-800/80 pt-5">
          <span>Private local inference · Verifiable citations · Voice STT &amp; TTS</span>
          <span className="font-mono text-slate-500">DMRSCE v2.4</span>
        </div>
      </div>

      {/* Right Form Panel */}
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
              ← Home
            </Link>
          </div>

          <div className="bg-white rounded-3xl shadow-xl shadow-slate-200/70 p-8 border border-slate-200/80">
            <div className="mb-7">
              <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-indigo-50 border border-indigo-100 text-indigo-600 text-[11px] font-semibold mb-3">
                Workspace Access
              </span>
              <h1 className="text-2xl font-bold text-slate-900 mb-1.5">Sign in to D-MRSCE</h1>
              <p className="text-sm text-slate-500">
                Enter your credentials to continue to your dashboard.
              </p>
            </div>

            <form onSubmit={handleSubmit} className="space-y-5">
              <Input
                label="Username"
                type="text"
                placeholder="Enter your username"
                value={formData.username}
                onChange={(e) => setFormData({ ...formData, username: e.target.value })}
                required
              />

              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1.5">
                  Password
                </label>
                <div className="relative">
                  <input
                    type={showPassword ? 'text' : 'password'}
                    placeholder="Enter your password"
                    value={formData.password}
                    onChange={(e) => setFormData({ ...formData, password: e.target.value })}
                    required
                    className="w-full px-4 py-2.5 pr-11 border border-slate-200 hover:border-slate-300 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-500 transition-all text-slate-900 placeholder:text-slate-400 bg-white"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword(!showPassword)}
                    className="absolute inset-y-0 right-0 px-3.5 text-slate-400 hover:text-slate-600"
                    aria-label={showPassword ? 'Hide password' : 'Show password'}
                  >
                    {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                  </button>
                </div>
              </div>

              <Button
                type="submit"
                variant="primary"
                size="lg"
                isLoading={isLoading}
                className="w-full bg-gradient-to-r from-indigo-600 to-violet-600 hover:from-indigo-700 hover:to-violet-700"
              >
                Sign In
              </Button>
            </form>

            <div className="mt-6 pt-5 border-t border-slate-100">
              <div className="rounded-2xl bg-slate-50 border border-slate-200/80 p-4 text-center space-y-1.5">
                <p className="text-xs font-semibold uppercase tracking-wider text-indigo-600">
                  Account Provisioning
                </p>
                <p className="text-sm text-slate-600">
                  Don&apos;t have an account? Please{' '}
                  <Link
                    href="/auth/signup"
                    className="text-indigo-600 hover:text-indigo-700 font-semibold underline decoration-indigo-300 underline-offset-2"
                  >
                    contact administration
                  </Link>{' '}
                  to request workspace access.
                </p>
              </div>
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
