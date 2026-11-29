'use client';

import React, { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import {
  FileText,
  Video,
  Layers,
  BookOpen,
  BrainCircuit,
  HardDrive,
  Crown,
  Activity,
  BarChart3,
  Clock,
} from 'lucide-react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip as RechartsTooltip,
  LineChart,
  Line,
  Legend,
} from 'recharts';
import { useApp } from '@/contexts/AppContext';
import { useSaaS } from '@/contexts/SaaSContext';
import { studyAPI, analyticsAPI } from '@/services/api';
import { Card } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import { DemoBanner } from '@/components/ui/DemoBanner';
import { Skeleton } from '@/components/ui/Skeleton';

export default function UsagePage() {
  const router = useRouter();
  const { pdfHistory, videoHistory } = useApp();
  const { currentPlan } = useSaaS();

  const [studyAnalytics, setStudyAnalytics] = useState<any>(null);
  const [ragMetrics, setRagMetrics] = useState<any>(null);
  const [latencyData, setLatencyData] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const loadAll = async () => {
      try {
        const [studyRes, metricsRes, latencyRes] = await Promise.all([
          studyAPI.getStudyAnalytics().catch(() => ({ data: null })),
          analyticsAPI.getMetrics().catch(() => ({ data: null })),
          analyticsAPI.getLatency().catch(() => ({ data: [] })),
        ]);
        if (studyRes?.data) setStudyAnalytics(studyRes.data);
        if (metricsRes?.data) setRagMetrics(metricsRes.data);
        if (Array.isArray(latencyRes?.data)) setLatencyData(latencyRes.data);
      } finally {
        setLoading(false);
      }
    };
    loadAll();
  }, []);

  const totalPdfBytes = pdfHistory.reduce((acc, p: any) => acc + (p.file_size || 0), 0);
  const totalPdfMb = +(totalPdfBytes / 1024 / 1024).toFixed(2);
  const totalPdfChunks = pdfHistory.reduce((acc, p: any) => acc + (p.total_chunks || 0), 0);
  const totalVideoChunks = videoHistory.reduce(
    (acc, v: any) => acc + (v.total_chunks || v.total_segments || 0),
    0
  );
  const totalVideoMinutes = Math.round(
    videoHistory.reduce((acc, v: any) => acc + (v.duration_seconds || v.duration || 0), 0) / 60
  );

  const boxData = studyAnalytics?.flashcards?.box_distribution
    ? [1, 2, 3, 4, 5].map((lvl) => ({
        box: `Box ${lvl}`,
        cards: studyAnalytics.flashcards.box_distribution[`box_${lvl}`] || 0,
      }))
    : [];

  const libraryComparisonData = [
    { name: 'PDFs', count: pdfHistory.length, chunks: totalPdfChunks },
    { name: 'Videos', count: videoHistory.length, chunks: totalVideoChunks },
  ];

  const quotaBars = [
    {
      label: 'PDF Documents',
      used: pdfHistory.length,
      limit: currentPlan.quotas.pdfs,
      unit: 'docs',
      color: 'bg-teal-500',
    },
    {
      label: 'YouTube Videos',
      used: videoHistory.length,
      limit: currentPlan.quotas.videos,
      unit: 'videos',
      color: 'bg-rose-500',
    },
    {
      label: 'Document Storage',
      used: totalPdfMb,
      limit: currentPlan.quotas.storageMb,
      unit: 'MB',
      color: 'bg-indigo-600',
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 tracking-tight">
            Usage &amp; Analytics
          </h1>
          <p className="text-sm text-slate-500 mt-1">
            Live metrics from your indexed documents, videos, study sessions, and RAG pipeline
          </p>
        </div>
        <button
          onClick={() => router.push('/dashboard/subscription')}
          className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-indigo-50 hover:bg-indigo-100 border border-indigo-200 text-indigo-700 text-xs font-semibold transition-colors self-start sm:self-auto"
        >
          <Crown className="w-4 h-4" />
          Current Preview: {currentPlan.name}
        </button>
      </div>

      {/* Real Workspace Metrics */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <Card className="p-5">
          <div className="flex items-center justify-between mb-3">
            <div className="w-10 h-10 rounded-xl bg-teal-50 text-teal-600 flex items-center justify-center">
              <FileText className="w-5 h-5" />
            </div>
            <Badge variant="emerald">Live</Badge>
          </div>
          <p className="text-2xl font-extrabold text-slate-900">{pdfHistory.length}</p>
          <p className="text-xs font-semibold text-slate-600 mt-0.5">Uploaded PDFs</p>
          <p className="text-[11px] text-slate-400 mt-1">
            {totalPdfMb} MB · {totalPdfChunks.toLocaleString()} chunks
          </p>
        </Card>

        <Card className="p-5">
          <div className="flex items-center justify-between mb-3">
            <div className="w-10 h-10 rounded-xl bg-rose-50 text-rose-600 flex items-center justify-center">
              <Video className="w-5 h-5" />
            </div>
            <Badge variant="emerald">Live</Badge>
          </div>
          <p className="text-2xl font-extrabold text-slate-900">{videoHistory.length}</p>
          <p className="text-xs font-semibold text-slate-600 mt-0.5">Processed Videos</p>
          <p className="text-[11px] text-slate-400 mt-1">
            {totalVideoMinutes} min · {totalVideoChunks.toLocaleString()} segments
          </p>
        </Card>

        <Card className="p-5">
          <div className="flex items-center justify-between mb-3">
            <div className="w-10 h-10 rounded-xl bg-violet-50 text-violet-600 flex items-center justify-center">
              <BookOpen className="w-5 h-5" />
            </div>
            <Badge variant="emerald">Live</Badge>
          </div>
          <p className="text-2xl font-extrabold text-slate-900">
            {studyAnalytics?.flashcards?.total_cards ?? 0}
          </p>
          <p className="text-xs font-semibold text-slate-600 mt-0.5">Flashcards Created</p>
          <p className="text-[11px] text-slate-400 mt-1">
            Accuracy: {studyAnalytics?.flashcards?.accuracy ?? 0}% ·{' '}
            {studyAnalytics?.flashcards?.due_cards ?? 0} due
          </p>
        </Card>

        <Card className="p-5">
          <div className="flex items-center justify-between mb-3">
            <div className="w-10 h-10 rounded-xl bg-amber-50 text-amber-600 flex items-center justify-center">
              <BrainCircuit className="w-5 h-5" />
            </div>
            <Badge variant="emerald">Live</Badge>
          </div>
          <p className="text-2xl font-extrabold text-slate-900">
            {studyAnalytics?.quizzes?.total_quizzes ?? 0}
          </p>
          <p className="text-xs font-semibold text-slate-600 mt-0.5">Quizzes Completed</p>
          <p className="text-[11px] text-slate-400 mt-1">
            Average score: {studyAnalytics?.quizzes?.avg_score ?? 0}%
          </p>
        </Card>
      </div>

      {/* UI Preview Plan Quotas */}
      <Card>
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 mb-5">
          <div>
            <h2 className="text-lg font-bold text-slate-900 flex items-center gap-2">
              <HardDrive className="w-5 h-5 text-indigo-600" />
              Plan Allowance Comparison
            </h2>
            <p className="text-xs text-slate-500">
              Your real workspace usage compared against {currentPlan.name} Plan UI preview limits
            </p>
          </div>
          <Badge variant="indigo">UI Preview Quotas</Badge>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-5 mb-5">
          {quotaBars.map((q) => {
            const pct = Math.min(100, Math.round((q.used / q.limit) * 100));
            return (
              <div
                key={q.label}
                className="p-4 rounded-2xl bg-slate-50 border border-slate-200/80 space-y-2.5"
              >
                <div className="flex justify-between text-xs font-bold text-slate-800">
                  <span>{q.label}</span>
                  <span>{pct}%</span>
                </div>
                <div className="h-2.5 rounded-full bg-slate-200 overflow-hidden">
                  <div
                    className={`h-full rounded-full ${q.color} transition-all duration-500`}
                    style={{ width: `${pct}%` }}
                  />
                </div>
                <p className="text-xs text-slate-500">
                  {q.used} / {q.limit.toLocaleString()} {q.unit}
                </p>
              </div>
            );
          })}
        </div>

        <DemoBanner
          title="Quota Enforcement is UI-Only"
          message="Plan limits shown above are visual previews for demonstration. Local processing continues based on your hardware and backend capacity."
        />
      </Card>

      {/* Real Visualizations */}
      {loading ? (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <Card>
            <Skeleton className="h-64 w-full" />
          </Card>
          <Card>
            <Skeleton className="h-64 w-full" />
          </Card>
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Indexed Chunks Breakdown */}
          <Card>
            <div className="flex items-center justify-between mb-4">
              <div>
                <h3 className="text-base font-bold text-slate-900 flex items-center gap-2">
                  <Layers className="w-4 h-4 text-indigo-600" />
                  Indexed Chunks by Source
                </h3>
                <p className="text-xs text-slate-500">Total vector chunks across PDFs and videos</p>
              </div>
              <Badge variant="emerald">Real Data</Badge>
            </div>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={libraryComparisonData}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e2e8f0" />
                  <XAxis dataKey="name" tick={{ fill: '#64748b', fontSize: 12 }} />
                  <YAxis tick={{ fill: '#64748b', fontSize: 12 }} />
                  <RechartsTooltip />
                  <Bar dataKey="chunks" name="Indexed Chunks" fill="#4f46e5" radius={[8, 8, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </Card>

          {/* Leitner Box Distribution */}
          <Card>
            <div className="flex items-center justify-between mb-4">
              <div>
                <h3 className="text-base font-bold text-slate-900 flex items-center gap-2">
                  <BarChart3 className="w-4 h-4 text-violet-600" />
                  Flashcard Mastery Distribution
                </h3>
                <p className="text-xs text-slate-500">Cards per Leitner Box (1 = New, 5 = Mastered)</p>
              </div>
              <Badge variant="emerald">Real Data</Badge>
            </div>
            {boxData.some((b) => b.cards > 0) ? (
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={boxData}>
                    <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e2e8f0" />
                    <XAxis dataKey="box" tick={{ fill: '#64748b', fontSize: 12 }} />
                    <YAxis allowDecimals={false} tick={{ fill: '#64748b', fontSize: 12 }} />
                    <RechartsTooltip />
                    <Bar dataKey="cards" name="Flashcards" fill="#0d9488" radius={[8, 8, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            ) : (
              <div className="h-64 flex flex-col items-center justify-center text-center text-slate-400 border border-dashed border-slate-200 rounded-2xl">
                <BookOpen className="w-8 h-8 mb-2 opacity-60" />
                <p className="text-sm font-medium text-slate-600">No flashcards generated yet</p>
                <p className="text-xs text-slate-400 mt-1">
                  Create flashcards from any PDF or video to track mastery here.
                </p>
              </div>
            )}
          </Card>

          {/* RAG Pipeline Latency & Quality */}
          <Card className="lg:col-span-2">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-4">
              <div>
                <h3 className="text-base font-bold text-slate-900 flex items-center gap-2">
                  <Activity className="w-4 h-4 text-rose-500" />
                  RAG Pipeline Latency &amp; Quality Telemetry
                </h3>
                <p className="text-xs text-slate-500">
                  Live backend evaluation logs from <code>/api/analytics</code>
                </p>
              </div>
              {ragMetrics && (
                <div className="flex flex-wrap gap-2 text-xs">
                  <Badge variant="indigo">
                    Evaluations: {ragMetrics.total_evaluations ?? 0}
                  </Badge>
                  <Badge variant="teal">
                    Faithfulness: {((ragMetrics.faithfulness || 0) * 100).toFixed(0)}%
                  </Badge>
                  <Badge variant="amber">
                    Relevance: {((ragMetrics.answer_relevance || 0) * 100).toFixed(0)}%
                  </Badge>
                </div>
              )}
            </div>

            {latencyData.length > 0 ? (
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={latencyData}>
                    <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e2e8f0" />
                    <XAxis dataKey="id" tick={{ fill: '#64748b', fontSize: 12 }} />
                    <YAxis tick={{ fill: '#64748b', fontSize: 12 }} />
                    <RechartsTooltip />
                    <Legend wrapperStyle={{ fontSize: '12px' }} />
                    <Line type="monotone" dataKey="embedding_ms" name="Embedding (ms)" stroke="#3b82f6" strokeWidth={2} dot={false} />
                    <Line type="monotone" dataKey="search_ms" name="Search (ms)" stroke="#10b981" strokeWidth={2} dot={false} />
                    <Line type="monotone" dataKey="rerank_ms" name="Rerank (ms)" stroke="#f59e0b" strokeWidth={2} dot={false} />
                    <Line type="monotone" dataKey="generation_ms" name="Generation (ms)" stroke="#6366f1" strokeWidth={2} dot={false} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            ) : (
              <div className="h-48 flex flex-col items-center justify-center text-center border border-dashed border-slate-200 rounded-2xl">
                <Clock className="w-8 h-8 text-slate-300 mb-2" />
                <p className="text-sm font-semibold text-slate-600">No latency telemetry logs yet</p>
                <p className="text-xs text-slate-400 mt-1">
                  Evaluation latency points will appear here once RAG evaluations are logged.
                </p>
              </div>
            )}
          </Card>
        </div>
      )}
    </div>
  );
}
