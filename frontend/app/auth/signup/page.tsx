'use client';

import { useState, useEffect, useMemo } from 'react';
import { useRouter } from 'next/navigation';
import Link from 'next/link';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { authService } from '@/services/auth';
import { useApp } from '@/contexts/AppContext';
import AnimatedBackground from '@/components/motion/AnimatedBackground';
import toast from 'react-hot-toast';
import {
  ShieldCheck,
  CheckCircle2,
  Eye,
  EyeOff,
  ArrowLeft,
  Sparkles,
  Database,
  Cpu,
  Lock,
} from 'lucide-react';

export default function SignupPage() {
  const router = useRouter();
  const { isAuthenticated, initializeAuth } = useApp();
  const [formData, setFormData] = useState({
    username: '',
    email: '',
    password: '',
    confirmPassword: '',
  });
  const [showPassword, setShowPassword] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [isChecking, setIsChecking] = useState(true);

  useEffect(() => {
    initializeAuth();
    const checkAuth = () => {
      const token = authService.getToken();
      if (token && isAuthenticated) {
        router.replace('/dashboard');
      } else {
        setIsChecking(false);
      }
    };
    checkAuth();
  }, [router, isAuthenticated, initializeAuth]);

  const passwordStrength = useMemo(() => {
    const p = formData.password;
    if (!p) return { score: 0, label: '', color: 'bg-slate-200' };
    let score = 0;
    if (p.length >= 6) score += 1;
    if (p.length >= 10) score += 1;
    if (/[A-Z]/.test(p) && /[0-9]/.test(p)) score += 1;
    if (/[^A-Za-z0-9]/.test(p)) score += 1;

    if (score <= 1) return { score: 1, label: 'Weak', color: 'bg-rose-500' };
    if (score === 2) return { score: 2, label: 'Fair', color: 'bg-amber-500' };
    if (score === 3) return { score: 3, label: 'Good', color: 'bg-indigo-500' };
    return { score: 4, label: 'Strong', color: 'bg-emerald-500' };
  }, [formData.password]);

  const validateForm = () => {
    const newErrors: Record<string, string> = {};

    if (formData.username.length < 3) {
      newErrors.username = 'Username must be at least 3 characters';
    }

    if (!formData.email.includes('@')) {
      newErrors.email = 'Please enter a valid email';
    }

    if (formData.password.length < 6) {
      newErrors.password = 'Password must be at least 6 characters';
    }

    if (formData.password !== formData.confirmPassword) {
      newErrors.confirmPassword = 'Passwords do not match';
    }

    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    if (!validateForm()) {
      return;
    }

    setIsLoading(true);

    try {
      await authService.signup(formData.username, formData.email, formData.password);
      toast.success('Account created successfully! Please login.');
      router.push('/auth/login');
    } catch (error: any) {
      toast.error(error.message || 'Signup failed');
    } finally {
      setIsLoading(false);
    }
  };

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
            Create Your Private Research Account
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

          {/* Live Architecture Preview Card */}
          <div className="mt-6 p-4 rounded-2xl bg-slate-800/70 border border-slate-700/70 backdrop-blur-md space-y-3">
            <div className="flex items-center justify-between text-xs">
              <span className="inline-flex items-center gap-1.5 font-semibold text-indigo-300">
                <Sparkles className="w-3.5 h-3.5" />
                Included in Your Local Workspace
              </span>
              <span className="inline-flex items-center gap-1.5 text-[11px] font-mono text-emerald-400">
                <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse" />
                Ready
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
          <span>Free local workspace · No credit card required</span>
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
            <div className="mb-6">
              <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-indigo-50 border border-indigo-100 text-indigo-600 text-[11px] font-semibold mb-3">
                Get Started Free
              </span>
              <h1 className="text-2xl font-bold text-slate-900 mb-1.5">Create your account</h1>
              <p className="text-sm text-slate-500">
                Join D-MRSCE and launch your AI research workspace.
              </p>
            </div>

            <form onSubmit={handleSubmit} className="space-y-4">
              <Input
                label="Username"
                type="text"
                placeholder="Choose a username"
                value={formData.username}
                onChange={(e) => setFormData({ ...formData, username: e.target.value })}
                error={errors.username}
                required
              />

              <Input
                label="Email"
                type="email"
                placeholder="Enter your email"
                value={formData.email}
                onChange={(e) => setFormData({ ...formData, email: e.target.value })}
                error={errors.email}
                required
              />

              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1.5">
                  Password
                </label>
                <div className="relative">
                  <input
                    type={showPassword ? 'text' : 'password'}
                    placeholder="Create a password (min. 6 characters)"
                    value={formData.password}
                    onChange={(e) => setFormData({ ...formData, password: e.target.value })}
                    required
                    className={`w-full px-4 py-2.5 pr-11 border rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-500 transition-all text-slate-900 placeholder:text-slate-400 bg-white ${
                      errors.password ? 'border-rose-400' : 'border-slate-200 hover:border-slate-300'
                    }`}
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
                {formData.password && (
                  <div className="mt-2 flex items-center gap-2">
                    <div className="flex-1 grid grid-cols-4 gap-1">
                      {[1, 2, 3, 4].map((lvl) => (
                        <div
                          key={lvl}
                          className={`h-1 rounded-full transition-colors ${
                            passwordStrength.score >= lvl ? passwordStrength.color : 'bg-slate-200'
                          }`}
                        />
                      ))}
                    </div>
                    <span className="text-[11px] font-medium text-slate-500">
                      {passwordStrength.label}
                    </span>
                  </div>
                )}
                {errors.password && (
                  <p className="mt-1.5 text-xs font-medium text-rose-600">{errors.password}</p>
                )}
              </div>

              <Input
                label="Confirm Password"
                type={showPassword ? 'text' : 'password'}
                placeholder="Confirm your password"
                value={formData.confirmPassword}
                onChange={(e) => setFormData({ ...formData, confirmPassword: e.target.value })}
                error={errors.confirmPassword}
                required
              />

              <Button
                type="submit"
                variant="primary"
                size="lg"
                isLoading={isLoading}
                className="w-full bg-gradient-to-r from-indigo-600 to-violet-600 hover:from-indigo-700 hover:to-violet-700 mt-2"
              >
                Create Account
              </Button>
            </form>

            <div className="mt-6 pt-5 border-t border-slate-100 text-center">
              <p className="text-sm text-slate-600">
                Already have an account?{' '}
                <Link
                  href="/auth/login"
                  className="text-indigo-600 hover:text-indigo-700 font-semibold"
                >
                  Sign in
                </Link>
              </p>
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
