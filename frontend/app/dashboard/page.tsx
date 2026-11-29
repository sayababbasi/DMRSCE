'use client';

import React, { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { motion } from 'framer-motion';
import {
  Sparkles,
  ArrowRight,
  FileText,
  Video,
  BookOpen,
  BrainCircuit,
  Code2,
  MessageSquare,
  Crown,
  BarChart3,
  Clock,
  Layers,
  CheckCircle2,
  HelpCircle,
  Play,
} from 'lucide-react';
import { useApp } from '@/contexts/AppContext';
import { useSaaS } from '@/contexts/SaaSContext';
import { studyAPI, healthCheck } from '@/services/api';
import { Card } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import { EmptyState } from '@/components/ui/EmptyState';

const MotionDiv = motion.div as any;

export default function DashboardPage() {
  const router = useRouter();
  const { user, pdfHistory, videoHistory, setChatContext } = useApp();
  const { currentPlan } = useSaaS();

  const [studyStats, setStudyStats] = useState<any>(null);
  const [backendOnline, setBackendOnline] = useState<boolean | null>(null);

  useEffect(() => {
    studyAPI
      .getStudyAnalytics()
      .then((res: any) => setStudyStats(res.data))
      .catch(() => setStudyStats(null));

    healthCheck()
      .then(() => setBackendOnline(true))
      .catch(() => setBackendOnline(false));
  }, []);

  const totalPdfChunks = pdfHistory.reduce((acc, p: any) => acc + (p.total_chunks || 0), 0);
  const totalVideoChunks = videoHistory.reduce(
    (acc, v: any) => acc + (v.total_chunks || v.total_segments || 0),
    0
  );
  const totalChunks = totalPdfChunks + totalVideoChunks;

  const quickActions = [
    {
      title: 'PDF Intelligence',
      desc: 'Upload research papers & ask grounded questions',
      icon: FileText,
      path: '/dashboard/pdf',
      accent: 'bg-teal-50 text-teal-600 border-teal-200',
    },
    {
      title: 'YouTube AI',
      desc: 'Transcribe lectures, summarize & chat',
      icon: Video,
      path: '/dashboard/youtube',
      accent: 'bg-rose-50 text-rose-600 border-rose-200',
    },
    {
      title: 'Flashcards',
      desc: 'Leitner Box 1–5 spaced repetition',
      icon: BookOpen,
      path: '/dashboard/flashcards',
      accent: 'bg-violet-50 text-violet-600 border-violet-200',
    },
    {
      title: 'Adaptive Quiz',
      desc: 'AI comprehension tests with explanations',
      icon: BrainCircuit,
      path: '/dashboard/quiz',
      accent: 'bg-amber-50 text-amber-600 border-amber-200',
    },
    {
      title: 'Code Review',
      desc: 'Monaco editor & structured AI diagnostics',
      icon: Code2,
      path: '/dashboard/code',
      accent: 'bg-indigo-50 text-indigo-600 border-indigo-200',
    },
  ];

  const kpis = [
    {
      label: 'Indexed PDFs',
      value: pdfHistory.length,
      sub: `${totalPdfChunks.toLocaleString()} chunks`,
      icon: FileText,
      color: 'text-teal-600 bg-teal-50',
    },
    {
      label: 'Processed Videos',
      value: videoHistory.length,
      sub: `${totalVideoChunks.toLocaleString()} segments`,
      icon: Video,
      color: 'text-rose-600 bg-rose-50',
    },
    {
      label: 'Flashcards',
      value: studyStats?.flashcards?.total_cards ?? 0,
      sub: `${studyStats?.flashcards?.due_cards ?? 0} due for review`,
      icon: BookOpen,
      color: 'text-violet-600 bg-violet-50',
    },
    {
      label: 'Quizzes Completed',
      value: studyStats?.quizzes?.total_quizzes ?? 0,
      sub: `Avg score: ${studyStats?.quizzes?.avg_score ?? 0}%`,
      icon: BrainCircuit,
      color: 'text-amber-600 bg-amber-50',
    },
  ];

  const pdfQuotaPct = Math.min(100, Math.round((pdfHistory.length / currentPlan.quotas.pdfs) * 100));
  const videoQuotaPct = Math.min(
    100,
    Math.round((videoHistory.length / currentPlan.quotas.videos) * 100)
  );

  return (
    <div className="space-y-7">
      {/* Welcome Hero Banner */}
      <MotionDiv
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        className="bg-white rounded-3xl border border-slate-200/80 shadow-sm overflow-hidden"
      >
        <div className="grid lg:grid-cols-12 items-center">
          <div className="lg:col-span-8 p-6 sm:p-8 lg:p-10 space-y-4">
            <div className="flex flex-wrap items-center gap-2.5">
              <Badge variant="indigo" dot>
                {currentPlan.name} Plan (Preview)
              </Badge>
              {backendOnline !== null && (
                <Badge variant={backendOnline ? 'emerald' : 'amber'} dot>
                  {backendOnline ? 'Local AI Backend Online' : 'Backend Status Unreachable'}
                </Badge>
              )}
            </div>

            <h1 className="text-2xl sm:text-3xl lg:text-4xl font-extrabold text-slate-900 tracking-tight">
              Welcome back,{' '}
              <span className="text-transparent bg-clip-text bg-gradient-to-r from-indigo-600 to-violet-600">
                {user?.username || 'Researcher'}
              </span>
            </h1>

            <p className="text-slate-600 text-sm sm:text-base max-w-2xl leading-relaxed">
              Your local multimodal AI workspace is ready. You currently have{' '}
              <strong className="text-slate-900">{pdfHistory.length}</strong> PDFs and{' '}
              <strong className="text-slate-900">{videoHistory.length}</strong> YouTube videos
              indexed across <strong className="text-slate-900">{totalChunks.toLocaleString()}</strong>{' '}
              vector chunks.
            </p>

            <div className="flex flex-wrap gap-3 pt-1">
              <button
                onClick={() => router.push('/dashboard/pdf')}
                className="px-5 py-2.5 bg-gradient-to-r from-indigo-600 to-violet-600 hover:from-indigo-700 hover:to-violet-700 text-white rounded-xl text-sm font-semibold shadow-md shadow-indigo-200 transition-all inline-flex items-center gap-2"
              >
                Upload PDF <ArrowRight className="w-4 h-4" />
              </button>
              <button
                onClick={() => router.push('/dashboard/youtube')}
                className="px-5 py-2.5 bg-white border border-slate-200 hover:border-indigo-200 hover:bg-slate-50 text-slate-700 rounded-xl text-sm font-semibold transition-all inline-flex items-center gap-2"
              >
                <Video className="w-4 h-4 text-rose-500" />
                Process Video
              </button>
              <button
                onClick={() => router.push('/dashboard/help')}
                className="px-4 py-2.5 text-slate-500 hover:text-indigo-600 text-sm font-medium inline-flex items-center gap-1.5"
              >
                <HelpCircle className="w-4 h-4" />
                Quick Guide
              </button>
            </div>
          </div>

          {/* Plan Quota Snapshot */}
          <div className="lg:col-span-4 bg-slate-50/90 border-t lg:border-t-0 lg:border-l border-slate-200/80 p-6 sm:p-8 h-full flex flex-col justify-between space-y-5">
            <div>
              <div className="flex items-center justify-between mb-4">
                <span className="text-xs font-bold uppercase tracking-wider text-slate-500 flex items-center gap-1.5">
                  <Crown className="w-3.5 h-3.5 text-indigo-600" />
                  Plan Quota Preview
                </span>
                <button
                  onClick={() => router.push('/dashboard/usage')}
                  className="text-xs font-semibold text-indigo-600 hover:underline"
                >
                  Details →
                </button>
              </div>

              <div className="space-y-4">
                <div>
                  <div className="flex justify-between text-xs font-semibold mb-1.5">
                    <span className="text-slate-700">PDF Library</span>
                    <span className="text-slate-500">
                      {pdfHistory.length} / {currentPlan.quotas.pdfs}
                    </span>
                  </div>
                  <div className="h-2 rounded-full bg-slate-200 overflow-hidden">
                    <div
                      className="h-full rounded-full bg-teal-500 transition-all duration-500"
                      style={{ width: `${pdfQuotaPct}%` }}
                    />
                  </div>
                </div>

                <div>
                  <div className="flex justify-between text-xs font-semibold mb-1.5">
                    <span className="text-slate-700">Video Library</span>
                    <span className="text-slate-500">
                      {videoHistory.length} / {currentPlan.quotas.videos}
                    </span>
                  </div>
                  <div className="h-2 rounded-full bg-slate-200 overflow-hidden">
                    <div
                      className="h-full rounded-full bg-rose-500 transition-all duration-500"
                      style={{ width: `${videoQuotaPct}%` }}
                    />
                  </div>
                </div>
              </div>
            </div>

            <button
              onClick={() => router.push('/dashboard/subscription')}
              className="w-full py-2.5 px-4 rounded-xl bg-white border border-slate-200 hover:border-indigo-300 text-xs font-semibold text-slate-700 hover:text-indigo-700 transition-all flex items-center justify-center gap-2"
            >
              <Sparkles className="w-3.5 h-3.5 text-indigo-600" />
              Compare Free, Pro &amp; Premium
            </button>
          </div>
        </div>
      </MotionDiv>

      {/* Real Workspace KPIs */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {kpis.map((kpi) => {
          const Icon = kpi.icon;
          return (
            <Card key={kpi.label} className="p-5">
              <div className="flex items-start justify-between mb-3">
                <div className={`w-10 h-10 rounded-xl flex items-center justify-center ${kpi.color}`}>
                  <Icon className="w-5 h-5" />
                </div>
                <span className="text-[10px] font-semibold uppercase tracking-wider text-slate-400">
                  Live
                </span>
              </div>
              <p className="text-2xl sm:text-3xl font-extrabold text-slate-900">{kpi.value}</p>
              <p className="text-xs font-semibold text-slate-700 mt-0.5">{kpi.label}</p>
              <p className="text-[11px] text-slate-500 mt-1">{kpi.sub}</p>
            </Card>
          );
        })}
      </div>

      {/* Quick Launch Modules */}
      <div>
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-bold text-slate-900">AI Modules</h2>
          <button
            onClick={() => router.push('/dashboard/usage')}
            className="text-xs font-semibold text-indigo-600 hover:text-indigo-700 inline-flex items-center gap-1"
          >
            <BarChart3 className="w-3.5 h-3.5" />
            View Usage Analytics
          </button>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
          {quickActions.map((item) => {
            const Icon = item.icon;
            return (
              <Card
                key={item.title}
                hover
                onClick={() => router.push(item.path)}
                className="p-5 flex flex-col justify-between"
              >
                <div>
                  <div
                    className={`w-10 h-10 rounded-xl border flex items-center justify-center mb-3.5 ${item.accent}`}
                  >
                    <Icon className="w-5 h-5" />
                  </div>
                  <h3 className="font-bold text-sm text-slate-900 mb-1">{item.title}</h3>
                  <p className="text-xs text-slate-500 leading-relaxed">{item.desc}</p>
                </div>
                <div className="mt-4 pt-3 border-t border-slate-100 flex items-center text-xs font-semibold text-indigo-600">
                  Open <ArrowRight className="w-3.5 h-3.5 ml-1" />
                </div>
              </Card>
            );
          })}
        </div>
      </div>

      {/* Recent PDFs & Recent Videos */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Recent PDFs */}
        <Card>
          <div className="flex items-center justify-between mb-5">
            <div className="flex items-center gap-2.5">
              <div className="w-9 h-9 rounded-xl bg-teal-50 text-teal-600 flex items-center justify-center">
                <FileText className="w-4 h-4" />
              </div>
              <div>
                <h2 className="text-base font-bold text-slate-900">Recent PDFs</h2>
                <p className="text-xs text-slate-500">Jump straight into RAG chat or summaries</p>
              </div>
            </div>
            <button
              onClick={() => router.push('/dashboard/pdf')}
              className="text-xs font-semibold text-indigo-600 hover:underline"
            >
              View all
            </button>
          </div>

          {pdfHistory.length === 0 ? (
            <EmptyState
              icon={FileText}
              title="No PDFs uploaded yet"
              description="Upload an academic paper or report to start asking cited questions."
              action={
                <button
                  onClick={() => router.push('/dashboard/pdf')}
                  className="px-4 py-2 bg-indigo-600 hover:bg-indigo-700 text-white rounded-xl text-xs font-semibold transition-colors"
                >
                  Upload First PDF
                </button>
              }
            />
          ) : (
            <div className="space-y-2.5">
              {pdfHistory.slice(0, 4).map((pdf: any) => (
                <div
                  key={pdf.id}
                  className="flex items-center justify-between gap-3 p-3.5 rounded-xl border border-slate-200/80 hover:border-indigo-200 hover:bg-slate-50/70 transition-all"
                >
                  <div className="min-w-0 flex-1">
                    <p className="text-sm font-semibold text-slate-800 truncate">{pdf.filename}</p>
                    <div className="flex items-center gap-3 text-[11px] text-slate-500 mt-0.5">
                      {pdf.total_chunks && (
                        <span className="inline-flex items-center gap-1">
                          <Layers className="w-3 h-3" /> {pdf.total_chunks} chunks
                        </span>
                      )}
                      {pdf.uploaded_at && (
                        <span className="inline-flex items-center gap-1">
                          <Clock className="w-3 h-3" />{' '}
                          {new Date(pdf.uploaded_at).toLocaleDateString()}
                        </span>
                      )}
                    </div>
                  </div>
                  <div className="flex items-center gap-1.5 flex-shrink-0">
                    <button
                      onClick={() => {
                        setChatContext({ pdfId: pdf.id });
                        router.push(`/dashboard/chat?pdf=${pdf.id}`);
                      }}
                      className="px-3 py-1.5 rounded-lg bg-indigo-50 hover:bg-indigo-100 text-indigo-700 text-xs font-semibold inline-flex items-center gap-1.5 transition-colors"
                    >
                      <MessageSquare className="w-3.5 h-3.5" />
                      Chat
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </Card>

        {/* Recent Videos */}
        <Card>
          <div className="flex items-center justify-between mb-5">
            <div className="flex items-center gap-2.5">
              <div className="w-9 h-9 rounded-xl bg-rose-50 text-rose-600 flex items-center justify-center">
                <Video className="w-4 h-4" />
              </div>
              <div>
                <h2 className="text-base font-bold text-slate-900">Recent YouTube Videos</h2>
                <p className="text-xs text-slate-500">Watch, inspect transcripts, or ask AI</p>
              </div>
            </div>
            <button
              onClick={() => router.push('/dashboard/youtube')}
              className="text-xs font-semibold text-indigo-600 hover:underline"
            >
              View all
            </button>
          </div>

          {videoHistory.length === 0 ? (
            <EmptyState
              icon={Video}
              title="No videos processed yet"
              description="Paste a YouTube lecture link to transcribe and analyze it locally."
              action={
                <button
                  onClick={() => router.push('/dashboard/youtube')}
                  className="px-4 py-2 bg-indigo-600 hover:bg-indigo-700 text-white rounded-xl text-xs font-semibold transition-colors"
                >
                  Process First Video
                </button>
              }
            />
          ) : (
            <div className="space-y-2.5">
              {videoHistory.slice(0, 4).map((video: any) => (
                <div
                  key={video.id}
                  className="flex items-center justify-between gap-3 p-3.5 rounded-xl border border-slate-200/80 hover:border-indigo-200 hover:bg-slate-50/70 transition-all"
                >
                  <div className="min-w-0 flex-1">
                    <p className="text-sm font-semibold text-slate-800 truncate">
                      {video.title || `Video ${video.video_id}`}
                    </p>
                    <div className="flex items-center gap-3 text-[11px] text-slate-500 mt-0.5">
                      {video.channel_name && <span className="truncate">{video.channel_name}</span>}
                      {video.is_transcribed && (
                        <span className="inline-flex items-center gap-1 text-emerald-600 font-semibold">
                          <CheckCircle2 className="w-3 h-3" /> Transcribed
                        </span>
                      )}
                    </div>
                  </div>
                  <div className="flex items-center gap-1.5 flex-shrink-0">
                    <button
                      onClick={() => router.push(`/dashboard/youtube/${video.video_id}`)}
                      className="px-2.5 py-1.5 rounded-lg border border-slate-200 hover:bg-slate-100 text-slate-700 text-xs font-semibold inline-flex items-center gap-1 transition-colors"
                    >
                      <Play className="w-3 h-3" />
                      Open
                    </button>
                    <button
                      onClick={() => {
                        setChatContext({ videoId: video.video_id });
                        router.push(`/dashboard/chat?video=${video.video_id}`);
                      }}
                      className="px-3 py-1.5 rounded-lg bg-indigo-50 hover:bg-indigo-100 text-indigo-700 text-xs font-semibold inline-flex items-center gap-1.5 transition-colors"
                    >
                      <MessageSquare className="w-3.5 h-3.5" />
                      Chat
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}
