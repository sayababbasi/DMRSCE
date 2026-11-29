'use client';

import React, { useEffect, useState, useCallback } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Shield, Server, Database, Brain, Cpu, HardDrive, Users, FileText,
  Video, MessageSquare, Clock, RefreshCw, CheckCircle2, XCircle,
  Activity, Zap, BarChart3, Layers, Volume2, Mic,
  ChevronDown, ChevronUp, Globe, Box
} from 'lucide-react';
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip as RechartsTooltip, Legend, ResponsiveContainer,
  BarChart, Bar, RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis, Radar
} from 'recharts';
import { adminAPI, analyticsAPI } from '@/services/api';
import { useApp } from '@/contexts/AppContext';

// ─── Types ──────────────────────────────────────────────────────
interface DashboardData {
  system: {
    app_name: string;
    version: string;
    python_version: string;
    os: string;
    cpu_count: number;
    uptime: string;
    uptime_seconds: number;
  };
  database: {
    status: string;
    host: string;
    port: number;
    database: string;
    table_counts: Record<string, number>;
    error?: string;
  };
  vector_db: {
    status: string;
    connected: boolean;
    host: string;
    port: number;
    collections: Array<{
      name: string;
      points_count: number | string;
      vectors_count?: number | null;
      status?: string;
    }>;
    total_collections: number;
    error?: string;
  };
  models: Record<string, {
    name: string;
    status: string;
    type?: string;
    model_file?: string;
    path?: string;
    model_size?: string;
    device?: string;
    vector_size?: number;
    config?: Record<string, any>;
    error?: string;
  }>;
  services: Array<{
    name: string;
    description?: string;
    status: string;
    stats?: Record<string, any>;
    error?: string;
  }>;
  users: { total: number; active: number; admins: number; error?: string };
  content: {
    total_videos: number;
    total_pdfs: number;
    total_qa_queries: number;
    total_summaries: number;
    total_audio_hours: number;
    error?: string;
  };
  recent_activity: {
    recent_youtube_qa: Array<{ id: number; question: string; model: string; created_at: string }>;
    recent_youtube_summaries: Array<{ id: number; summary_type: string; model: string; created_at: string }>;
    recent_pdf_queries: Array<{ id: number; question: string; confidence: number; created_at: string }>;
    error?: string;
  };
}

// ─── Status helpers ─────────────────────────────────────────────
const StatusBadge = ({ status }: { status: string }) => {
  const label = status.replace(/_/g, ' ');
  const isGood = ['connected', 'healthy', 'operational', 'available'].includes(status);
  const isWarn = ['download_on_demand', 'degraded'].includes(status);

  const cls = isGood
    ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
    : isWarn
    ? 'bg-amber-50 text-amber-700 border-amber-200'
    : 'bg-red-50 text-red-700 border-red-200';

  const dotCls = isGood ? 'bg-emerald-500' : isWarn ? 'bg-amber-500' : 'bg-red-500';
  const pingCls = isGood ? 'bg-emerald-400' : isWarn ? 'bg-amber-400' : 'bg-red-400';

  return (
    <span className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold border capitalize ${cls}`}>
      <span className="relative flex h-2 w-2">
        <span className={`animate-ping absolute inline-flex h-full w-full rounded-full ${pingCls} opacity-75`} />
        <span className={`relative inline-flex rounded-full h-2 w-2 ${dotCls}`} />
      </span>
      {label}
    </span>
  );
};

// ─── Animated counter ───────────────────────────────────────────
const AnimatedNumber = ({ value }: { value: number }) => {
  const [display, setDisplay] = useState(0);
  useEffect(() => {
    if (value === 0) { setDisplay(0); return; }
    const duration = 800;
    const start = performance.now();
    const step = (now: number) => {
      const elapsed = now - start;
      const progress = Math.min(elapsed / duration, 1);
      const eased = 1 - Math.pow(1 - progress, 3);
      setDisplay(Math.round(value * eased));
      if (progress < 1) requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  }, [value]);
  return <>{display}</>;
};

// ─── Time ago ───────────────────────────────────────────────────
const timeAgo = (iso: string | null) => {
  if (!iso) return 'N/A';
  const diff = Date.now() - new Date(iso).getTime();
  const mins = Math.floor(diff / 60000);
  if (mins < 1) return 'Just now';
  if (mins < 60) return `${mins}m ago`;
  const hrs = Math.floor(mins / 60);
  if (hrs < 24) return `${hrs}h ago`;
  return `${Math.floor(hrs / 24)}d ago`;
};

// ─── Card wrapper ───────────────────────────────────────────────
const GlassCard = ({
  children, className = '', delay = 0
}: { children: React.ReactNode; className?: string; delay?: number }) => (
  <motion.div
    initial={{ opacity: 0, y: 16 }}
    animate={{ opacity: 1, y: 0 }}
    transition={{ duration: 0.4, delay }}
    // @ts-ignore
    className={`bg-white border border-slate-200 rounded-2xl shadow-sm ${className}`}
  >
    {children}
  </motion.div>
);

// ─── KPI icon map (explicit classes) ────────────────────────────
const kpiStyles: Record<string, { bg: string; text: string }> = {
  indigo:  { bg: 'bg-indigo-50',  text: 'text-indigo-600' },
  purple:  { bg: 'bg-purple-50',  text: 'text-purple-600' },
  sky:     { bg: 'bg-sky-50',     text: 'text-sky-600' },
  emerald: { bg: 'bg-emerald-50', text: 'text-emerald-600' },
  amber:   { bg: 'bg-amber-50',   text: 'text-amber-600' },
  rose:    { bg: 'bg-rose-50',    text: 'text-rose-600' },
};

// Service icon mapping
const getServiceIcon = (name: string) => {
  const map: Record<string, any> = {
    'PDF Q&A': FileText,
    'YouTube Processing': Video,
    'YouTube Q&A': MessageSquare,
    'Summarization': BarChart3,
    'Speech (STT / TTS)': Volume2,
    'Authentication': Shield,
  };
  return map[name] || Server;
};

// Model icon + gradient mapping
const modelConfig: Record<string, { icon: any; gradient: string }> = {
  llm:        { icon: Brain,   gradient: 'from-purple-50 to-indigo-50' },
  whisper:    { icon: Mic,     gradient: 'from-sky-50 to-cyan-50' },
  embeddings: { icon: Layers,  gradient: 'from-emerald-50 to-teal-50' },
  tts:        { icon: Volume2, gradient: 'from-rose-50 to-pink-50' },
};

// ═══════════════════════════════════════════════════════════════
// Main Page
// ═══════════════════════════════════════════════════════════════
export default function AdminPage() {
  const { isAuthenticated } = useApp();
  const [data, setData] = useState<DashboardData | null>(null);
  const [metrics, setMetrics] = useState<any>(null);
  const [latencyData, setLatencyData] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [lastRefresh, setLastRefresh] = useState<Date | null>(null);
  const [expandedSections, setExpandedSections] = useState<Record<string, boolean>>({
    services: true,
    models: true,
    database: true,
    analytics: true,
    activity: false,
  });

  const toggleSection = (key: string) =>
    setExpandedSections(prev => ({ ...prev, [key]: !prev[key] }));

  const fetchData = useCallback(async () => {
    try {
      setLoading(true);
      setError(null);
      const [res, metricsRes, latencyRes] = await Promise.all([
        adminAPI.getDashboard(),
        analyticsAPI.getMetrics().catch(() => ({ data: null })),
        analyticsAPI.getLatency().catch(() => ({ data: [] }))
      ]);
      setData(res.data);
      if (metricsRes?.data) setMetrics(metricsRes.data);
      if (latencyRes?.data) setLatencyData(latencyRes.data);
      setLastRefresh(new Date());
    } catch (err: any) {
      if (err.response?.status === 403) {
        setError('Access denied. Admin privileges required.');
      } else {
        setError(err.response?.data?.detail || err.message || 'Failed to load dashboard');
      }
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (isAuthenticated) {
      fetchData();
      const interval = setInterval(fetchData, 30000);
      return () => clearInterval(interval);
    }
  }, [isAuthenticated, fetchData]);

  // ─── Access guard ───────────────────────────────────────────
  if (!isAuthenticated) {
    return (
      <div className="min-h-screen bg-transparent flex items-center justify-center p-4">
        <div className="text-center">
          <Shield className="w-16 h-16 text-red-500 mx-auto mb-4" />
          <h2 className="text-xl font-bold text-slate-900 mb-2">Authentication Required</h2>
          <p className="text-slate-500">Please log in to access the admin panel.</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="min-h-screen bg-transparent flex items-center justify-center p-4">
        <div className="text-center max-w-md">
          <XCircle className="w-16 h-16 text-red-500 mx-auto mb-4" />
          <h2 className="text-xl font-bold text-slate-900 mb-2">Admin Panel Error</h2>
          <p className="text-slate-500 mb-6">{error}</p>
          <button onClick={fetchData} className="px-6 py-2.5 bg-indigo-600 hover:bg-indigo-700 text-white rounded-xl font-medium transition-colors">
            Retry
          </button>
        </div>
      </div>
    );
  }

  if (loading && !data) {
    return (
      <div className="min-h-screen bg-transparent flex items-center justify-center">
        <div className="text-center">
          <div className="relative w-16 h-16 mx-auto mb-6">
            <div className="absolute inset-0 rounded-full border-2 border-indigo-500/20" />
            <div className="absolute inset-0 rounded-full border-t-2 border-indigo-500 animate-spin" />
            <Shield className="w-6 h-6 text-indigo-600 absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2" />
          </div>
          <p className="text-slate-500 font-medium">Loading admin dashboard...</p>
        </div>
      </div>
    );
  }

  if (!data) return null;

  // ─── Derived values ─────────────────────────────────────────
  const totalDbRecords = data.database.table_counts
    ? Object.values(data.database.table_counts).reduce((a, b) => a + b, 0)
    : 0;
  const totalQdrantPoints = data.vector_db.collections
    ? data.vector_db.collections.reduce((sum, c) => sum + (typeof c.points_count === 'number' ? c.points_count : 0), 0)
    : 0;

  const kpis = [
    { icon: Clock, label: 'Uptime', value: data.system.uptime, color: 'indigo' },
    { icon: Cpu, label: 'CPU Cores', value: String(data.system.cpu_count), color: 'purple' },
    { icon: Globe, label: 'OS', value: data.system.os, color: 'sky' },
    { icon: Zap, label: 'Python', value: data.system.python_version, color: 'emerald' },
    { icon: Database, label: 'DB Records', value: totalDbRecords.toLocaleString(), color: 'amber' },
    { icon: Box, label: 'Vectors', value: totalQdrantPoints.toLocaleString(), color: 'rose' },
  ];

  const contentStats = [
    { icon: Video, label: 'Videos', value: data.content.total_videos, gradient: 'from-red-500 to-rose-600' },
    { icon: FileText, label: 'PDFs', value: data.content.total_pdfs, gradient: 'from-blue-500 to-indigo-600' },
    { icon: MessageSquare, label: 'QA Queries', value: data.content.total_qa_queries, gradient: 'from-emerald-500 to-teal-600' },
    { icon: BarChart3, label: 'Summaries', value: data.content.total_summaries, gradient: 'from-amber-500 to-orange-600' },
    { icon: Users, label: 'Users', value: data.users.total, gradient: 'from-purple-500 to-violet-600' },
  ];

  const userStats = [
    { label: 'Total Users', value: data.users.total, icon: Users, bg: 'bg-indigo-50', iconCls: 'text-indigo-600' },
    { label: 'Active Users', value: data.users.active, icon: CheckCircle2, bg: 'bg-emerald-50', iconCls: 'text-emerald-600' },
    { label: 'Admin Users', value: data.users.admins, icon: Shield, bg: 'bg-amber-50', iconCls: 'text-amber-600' },
  ];

  // ═══════════════════════════════════════════════════════════
  return (
    <div className="min-h-screen bg-transparent text-slate-900">
      {/* ── Header ──────────────────────────────────────────── */}
      <div className="mb-6 lg:mb-8 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-3xl lg:text-4xl font-bold text-slate-900 mb-2 bg-gradient-to-r from-primary-600 to-secondary-600 bg-clip-text text-transparent">
            Admin Control Panel
          </h1>
          <p className="text-base lg:text-lg text-slate-600">
            {data.system.app_name} v{data.system.version}
            {lastRefresh && <span className="ml-2">· Updated {timeAgo(lastRefresh.toISOString())}</span>}
          </p>
        </div>
        <button
          onClick={fetchData}
          disabled={loading}
          className="flex items-center justify-center gap-2 px-4 py-2.5 bg-white hover:bg-slate-50 border border-slate-200 rounded-xl text-sm font-medium text-slate-700 transition-all disabled:opacity-50 shadow-sm w-full sm:w-auto"
        >
          <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
          Refresh Dashboard
        </button>
      </div>

      <div className="max-w-7xl mx-auto px-4 sm:px-6 py-8 space-y-8">

        {/* ── System Overview KPI Row ───────────────────────── */}
        <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
          {kpis.map((kpi, i) => {
            const styles = kpiStyles[kpi.color] || kpiStyles.indigo;
            const Icon = kpi.icon;
            return (
              <GlassCard key={kpi.label} delay={i * 0.05} className="p-4">
                <div className="flex items-center gap-3">
                  <div className={`w-9 h-9 rounded-lg ${styles.bg} flex items-center justify-center flex-shrink-0`}>
                    <Icon className={`w-4 h-4 ${styles.text}`} />
                  </div>
                  <div className="min-w-0">
                    <p className="text-[10px] uppercase tracking-wider text-slate-500 font-semibold">{kpi.label}</p>
                    <p className="text-sm font-bold text-slate-900 truncate">{kpi.value}</p>
                  </div>
                </div>
              </GlassCard>
            );
          })}
        </div>

        {/* ── Content Stats ─────────────────────────────────── */}
        <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
          {contentStats.map((stat, i) => {
            const Icon = stat.icon;
            return (
              <GlassCard key={stat.label} delay={0.3 + i * 0.05} className="p-5 overflow-hidden relative group">
                <div className={`absolute -top-8 -right-8 w-24 h-24 rounded-full bg-gradient-to-br ${stat.gradient} opacity-[0.07] group-hover:opacity-[0.12] transition-opacity duration-500`} />
                <Icon className="w-5 h-5 text-slate-500 mb-3" />
                <p className="text-3xl font-extrabold text-slate-900 mb-1">
                  <AnimatedNumber value={stat.value} />
                </p>
                <p className="text-xs text-slate-500 font-medium uppercase tracking-wider">{stat.label}</p>
              </GlassCard>
            );
          })}
        </div>

        {/* ── Services Health ───────────────────────────────── */}
        <GlassCard delay={0.5} className="overflow-hidden">
          <button
            onClick={() => toggleSection('services')}
            className="w-full flex items-center justify-between p-5 hover:bg-slate-50 transition-colors"
          >
            <div className="flex items-center gap-3">
              <Activity className="w-5 h-5 text-indigo-600" />
              <h2 className="text-base font-bold text-slate-900">Services Health</h2>
              <span className="text-xs text-slate-500 font-medium">
                {data.services.filter(s => s.status === 'operational').length}/{data.services.length} operational
              </span>
            </div>
            {expandedSections.services ? <ChevronUp className="w-4 h-4 text-slate-500" /> : <ChevronDown className="w-4 h-4 text-slate-500" />}
          </button>
          <AnimatePresence>
            {expandedSections.services && (
              <motion.div
                initial={{ height: 0, opacity: 0 }}
                animate={{ height: 'auto', opacity: 1 }}
                exit={{ height: 0, opacity: 0 }}
                transition={{ duration: 0.3 }}
                // @ts-ignore
                className="overflow-hidden"
              >
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4 px-5 pb-5">
                  {data.services.map((svc, i) => {
                    const SvcIcon = getServiceIcon(svc.name);
                    return (
                      <motion.div
                        key={svc.name}
                        initial={{ opacity: 0, y: 10 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ delay: i * 0.05 }}
                        // @ts-ignore
                        className="bg-slate-50 rounded-xl p-4 border border-slate-100 hover:border-slate-300 transition-colors"
                      >
                        <div className="flex items-start justify-between mb-3">
                          <div className="flex items-center gap-2.5">
                            <SvcIcon className="w-4 h-4 text-slate-500" />
                            <h3 className="text-sm font-semibold text-slate-900">{svc.name}</h3>
                          </div>
                          <StatusBadge status={svc.status} />
                        </div>
                        {svc.description && (
                          <p className="text-xs text-slate-500 mb-3 leading-relaxed">{svc.description}</p>
                        )}
                        {svc.stats && Object.keys(svc.stats).length > 0 && (
                          <div className="flex flex-wrap gap-3 pt-2 border-t border-slate-100">
                            {Object.entries(svc.stats).map(([key, val]) => (
                              <div key={key}>
                                <span className="text-[10px] text-slate-500 uppercase tracking-wider">{key.replace(/_/g, ' ')}</span>
                                <p className="text-sm font-bold text-slate-800">{typeof val === 'number' ? val.toLocaleString() : val}</p>
                              </div>
                            ))}
                          </div>
                        )}
                      </motion.div>
                    );
                  })}
                </div>
              </motion.div>
            )}
          </AnimatePresence>
        </GlassCard>

        {/* ── AI Models ─────────────────────────────────────── */}
        <GlassCard delay={0.6} className="overflow-hidden">
          <button
            onClick={() => toggleSection('models')}
            className="w-full flex items-center justify-between p-5 hover:bg-slate-50 transition-colors"
          >
            <div className="flex items-center gap-3">
              <Brain className="w-5 h-5 text-purple-600" />
              <h2 className="text-base font-bold text-slate-900">AI Models</h2>
            </div>
            {expandedSections.models ? <ChevronUp className="w-4 h-4 text-slate-500" /> : <ChevronDown className="w-4 h-4 text-slate-500" />}
          </button>
          <AnimatePresence>
            {expandedSections.models && (
              <motion.div
                initial={{ height: 0, opacity: 0 }}
                animate={{ height: 'auto', opacity: 1 }}
                exit={{ height: 0, opacity: 0 }}
                transition={{ duration: 0.3 }}
                // @ts-ignore
                className="overflow-hidden"
              >
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4 px-5 pb-5">
                  {Object.entries(data.models).map(([key, model], i) => {
                    const cfg = modelConfig[key] || { icon: Cpu, gradient: 'from-slate-800 to-slate-900' };
                    const MIcon = cfg.icon;
                    return (
                      <motion.div
                        key={key}
                        initial={{ opacity: 0, x: -10 }}
                        animate={{ opacity: 1, x: 0 }}
                        transition={{ delay: i * 0.08 }}
                        // @ts-ignore
                        className={`bg-gradient-to-br ${cfg.gradient} rounded-xl p-5 border border-slate-100`}
                      >
                        <div className="flex items-start justify-between mb-3">
                          <div className="flex items-center gap-3">
                            <div className="w-10 h-10 rounded-lg bg-white/80 flex items-center justify-center">
                              <MIcon className="w-5 h-5 text-slate-800" />
                            </div>
                            <div>
                              <h3 className="text-sm font-bold text-slate-900">{model.name}</h3>
                              <p className="text-[10px] uppercase tracking-wider text-slate-500 font-semibold">{key}</p>
                            </div>
                          </div>
                          <StatusBadge status={model.status} />
                        </div>

                        <div className="space-y-2 text-xs">
                          {model.path && model.path !== 'not configured' && model.path !== 'not found' && (
                            <div className="flex items-start gap-2">
                              <span className="text-slate-500 flex-shrink-0 w-12">Path</span>
                              <span className="text-slate-500 break-all font-mono text-[10px]">{model.path}</span>
                            </div>
                          )}
                          {model.model_file && (
                            <div className="flex items-center gap-2">
                              <span className="text-slate-500 w-12">File</span>
                              <span className="text-slate-800 font-medium">{model.model_file}</span>
                            </div>
                          )}
                          {model.model_size && (
                            <div className="flex items-center gap-2">
                              <span className="text-slate-500 w-12">Size</span>
                              <span className="text-slate-800 font-medium">{model.model_size}</span>
                            </div>
                          )}
                          {model.vector_size && (
                            <div className="flex items-center gap-2">
                              <span className="text-slate-500 w-12">Dim</span>
                              <span className="text-slate-800 font-medium">{model.vector_size}</span>
                            </div>
                          )}
                        </div>

                        {model.config && Object.keys(model.config).length > 0 && (
                          <div className="mt-3 pt-3 border-t border-slate-100 grid grid-cols-2 gap-2">
                            {Object.entries(model.config).map(([ck, cv]) => (
                              <div key={ck}>
                                <span className="text-[10px] text-slate-500 uppercase tracking-wider">{ck.replace(/_/g, ' ')}</span>
                                <p className="text-xs font-semibold text-slate-800">{String(cv)}</p>
                              </div>
                            ))}
                          </div>
                        )}
                      </motion.div>
                    );
                  })}
                </div>
              </motion.div>
            )}
          </AnimatePresence>
        </GlassCard>

        {/* ── Database & Vector DB ──────────────────────────── */}
        <GlassCard delay={0.7} className="overflow-hidden">
          <button
            onClick={() => toggleSection('database')}
            className="w-full flex items-center justify-between p-5 hover:bg-slate-50 transition-colors"
          >
            <div className="flex items-center gap-3">
              <Database className="w-5 h-5 text-amber-600" />
              <h2 className="text-base font-bold text-slate-900">Database & Vector Store</h2>
            </div>
            {expandedSections.database ? <ChevronUp className="w-4 h-4 text-slate-500" /> : <ChevronDown className="w-4 h-4 text-slate-500" />}
          </button>
          <AnimatePresence>
            {expandedSections.database && (
              <motion.div
                initial={{ height: 0, opacity: 0 }}
                animate={{ height: 'auto', opacity: 1 }}
                exit={{ height: 0, opacity: 0 }}
                transition={{ duration: 0.3 }}
                // @ts-ignore
                className="overflow-hidden"
              >
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4 px-5 pb-5">
                  {/* PostgreSQL */}
                  <div className="bg-slate-50 rounded-xl p-5 border border-slate-100">
                    <div className="flex items-center justify-between mb-4">
                      <div className="flex items-center gap-2.5">
                        <Database className="w-4 h-4 text-sky-600" />
                        <h3 className="text-sm font-bold text-slate-900">PostgreSQL</h3>
                      </div>
                      <StatusBadge status={data.database.status} />
                    </div>
                    <div className="space-y-1.5 text-xs mb-4">
                      <div className="flex justify-between"><span className="text-slate-500">Host</span><span className="text-slate-800 font-mono">{data.database.host}:{data.database.port}</span></div>
                      <div className="flex justify-between"><span className="text-slate-500">Database</span><span className="text-slate-800 font-mono">{data.database.database}</span></div>
                    </div>
                    {data.database.table_counts && (
                      <div className="space-y-1.5">
                        <p className="text-[10px] uppercase tracking-wider text-slate-500 font-semibold mb-2">Table Rows</p>
                        {Object.entries(data.database.table_counts).map(([tbl, count]) => (
                          <div key={tbl} className="flex items-center justify-between">
                            <span className="text-xs text-slate-500">{tbl.replace(/_/g, ' ')}</span>
                            <span className="text-xs font-bold text-slate-800">{count.toLocaleString()}</span>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>

                  {/* Qdrant */}
                  <div className="bg-slate-50 rounded-xl p-5 border border-slate-100">
                    <div className="flex items-center justify-between mb-4">
                      <div className="flex items-center gap-2.5">
                        <HardDrive className="w-4 h-4 text-emerald-600" />
                        <h3 className="text-sm font-bold text-slate-900">Qdrant Vector DB</h3>
                      </div>
                      <StatusBadge status={data.vector_db.status} />
                    </div>
                    <div className="space-y-1.5 text-xs mb-4">
                      <div className="flex justify-between"><span className="text-slate-500">Host</span><span className="text-slate-800 font-mono">{data.vector_db.host}:{data.vector_db.port}</span></div>
                      <div className="flex justify-between"><span className="text-slate-500">Connected</span><span className={data.vector_db.connected ? 'text-emerald-600 font-semibold' : 'text-red-500 font-semibold'}>{data.vector_db.connected ? 'Yes' : 'No'}</span></div>
                      <div className="flex justify-between"><span className="text-slate-500">Collections</span><span className="text-slate-800 font-bold">{data.vector_db.total_collections}</span></div>
                    </div>
                    {data.vector_db.collections && data.vector_db.collections.length > 0 && (
                      <div className="space-y-2">
                        <p className="text-[10px] uppercase tracking-wider text-slate-500 font-semibold mb-2">Collections</p>
                        {data.vector_db.collections.map((col) => (
                          <div key={col.name} className="flex items-center justify-between bg-white rounded-lg px-3 py-2">
                            <span className="text-xs text-slate-500 font-mono">{col.name}</span>
                            <span className="text-xs font-bold text-slate-800">{typeof col.points_count === 'number' ? col.points_count.toLocaleString() : col.points_count} pts</span>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                </div>
              </motion.div>
            )}
          </AnimatePresence>
        </GlassCard>

        {/* ── Analytics & Evaluation ──────────────────────── */}
        <GlassCard delay={0.75} className="overflow-hidden">
          <button
            onClick={() => toggleSection('analytics')}
            className="w-full flex items-center justify-between p-5 hover:bg-slate-50 transition-colors"
          >
            <div className="flex items-center gap-3">
              <BarChart3 className="w-5 h-5 text-indigo-600" />
              <h2 className="text-base font-bold text-slate-900">Evaluation & Latency Analytics</h2>
            </div>
            {expandedSections.analytics ? <ChevronUp className="w-4 h-4 text-slate-500" /> : <ChevronDown className="w-4 h-4 text-slate-500" />}
          </button>
          <AnimatePresence>
            {expandedSections.analytics && metrics && latencyData && (
              <motion.div
                initial={{ height: 0, opacity: 0 }}
                animate={{ height: 'auto', opacity: 1 }}
                exit={{ height: 0, opacity: 0 }}
                transition={{ duration: 0.3 }}
                // @ts-ignore
                className="overflow-hidden"
              >
                <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 px-5 pb-5">
                  {/* Radar Chart for Metrics */}
                  <div className="bg-slate-50 rounded-xl p-5 border border-slate-100">
                    <h3 className="text-sm font-bold text-slate-900 mb-4">Average Evaluation Metrics</h3>
                    <div className="h-64">
                      <ResponsiveContainer width="100%" height="100%">
                        <RadarChart data={[
                          { subject: 'Faithfulness', A: metrics.faithfulness * 100, fullMark: 100 },
                          { subject: 'Relevance', A: metrics.answer_relevance * 100, fullMark: 100 },
                          { subject: 'Precision', A: metrics.context_precision * 100, fullMark: 100 },
                          { subject: 'Recall', A: metrics.context_recall * 100, fullMark: 100 },
                          { subject: 'MRR', A: metrics.mrr * 100, fullMark: 100 }
                        ]}>
                          <PolarGrid />
                          <PolarAngleAxis dataKey="subject" tick={{ fill: '#64748b', fontSize: 12 }} />
                          <PolarRadiusAxis angle={30} domain={[0, 100]} />
                          <Radar name="Metrics (%)" dataKey="A" stroke="#6366f1" fill="#6366f1" fillOpacity={0.5} />
                          <RechartsTooltip />
                        </RadarChart>
                      </ResponsiveContainer>
                    </div>
                  </div>

                  {/* Line Chart for Latency */}
                  <div className="bg-slate-50 rounded-xl p-5 border border-slate-100">
                    <h3 className="text-sm font-bold text-slate-900 mb-4">Pipeline Latency (ms)</h3>
                    <div className="h-64">
                      <ResponsiveContainer width="100%" height="100%">
                        <LineChart data={latencyData}>
                          <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e2e8f0" />
                          <XAxis dataKey="id" tick={{ fill: '#64748b', fontSize: 12 }} />
                          <YAxis tick={{ fill: '#64748b', fontSize: 12 }} />
                          <RechartsTooltip contentStyle={{ borderRadius: '8px', border: 'none', boxShadow: '0 4px 6px -1px rgb(0 0 0 / 0.1)' }} />
                          <Legend wrapperStyle={{ fontSize: '12px' }} />
                          <Line type="monotone" dataKey="embedding_ms" name="Embedding" stroke="#3b82f6" strokeWidth={2} dot={false} />
                          <Line type="monotone" dataKey="search_ms" name="Search" stroke="#10b981" strokeWidth={2} dot={false} />
                          <Line type="monotone" dataKey="rerank_ms" name="Rerank" stroke="#f59e0b" strokeWidth={2} dot={false} />
                          <Line type="monotone" dataKey="generation_ms" name="Generation" stroke="#8b5cf6" strokeWidth={2} dot={false} />
                        </LineChart>
                      </ResponsiveContainer>
                    </div>
                  </div>
                </div>
              </motion.div>
            )}
          </AnimatePresence>
        </GlassCard>

        {/* ── User Stats ────────────────────────────────────── */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {userStats.map((stat, i) => {
            const Icon = stat.icon;
            return (
              <GlassCard key={stat.label} delay={0.8 + i * 0.05} className="p-5">
                <div className="flex items-center gap-3">
                  <div className={`w-11 h-11 rounded-xl ${stat.bg} flex items-center justify-center`}>
                    <Icon className={`w-5 h-5 ${stat.iconCls}`} />
                  </div>
                  <div>
                    <p className="text-3xl font-extrabold text-slate-900"><AnimatedNumber value={stat.value} /></p>
                    <p className="text-xs text-slate-500 font-medium uppercase tracking-wider">{stat.label}</p>
                  </div>
                </div>
              </GlassCard>
            );
          })}
        </div>

        {/* ── Recent Activity ───────────────────────────────── */}
        <GlassCard delay={0.9} className="overflow-hidden">
          <button
            onClick={() => toggleSection('activity')}
            className="w-full flex items-center justify-between p-5 hover:bg-slate-50 transition-colors"
          >
            <div className="flex items-center gap-3">
              <Clock className="w-5 h-5 text-rose-600" />
              <h2 className="text-base font-bold text-slate-900">Recent Activity</h2>
            </div>
            {expandedSections.activity ? <ChevronUp className="w-4 h-4 text-slate-500" /> : <ChevronDown className="w-4 h-4 text-slate-500" />}
          </button>
          <AnimatePresence>
            {expandedSections.activity && (
              <motion.div
                initial={{ height: 0, opacity: 0 }}
                animate={{ height: 'auto', opacity: 1 }}
                exit={{ height: 0, opacity: 0 }}
                transition={{ duration: 0.3 }}
                // @ts-ignore
                className="overflow-hidden"
              >
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4 px-5 pb-5">
                  {/* YouTube QA */}
                  <div>
                    <p className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-3 flex items-center gap-2">
                      <Video className="w-3.5 h-3.5 text-red-500" /> YouTube Q&A
                    </p>
                    {data.recent_activity.recent_youtube_qa?.length > 0 ? (
                      <div className="space-y-2">
                        {data.recent_activity.recent_youtube_qa.map((qa) => (
                          <div key={qa.id} className="bg-slate-50 rounded-lg p-3 border border-slate-100">
                            <p className="text-xs text-slate-800 mb-1 line-clamp-2">{qa.question}</p>
                            <div className="flex items-center justify-between">
                              <span className="text-[10px] text-slate-500 font-mono">{qa.model}</span>
                              <span className="text-[10px] text-slate-500">{timeAgo(qa.created_at)}</span>
                            </div>
                          </div>
                        ))}
                      </div>
                    ) : <p className="text-xs text-slate-600 italic">No activity yet</p>}
                  </div>

                  {/* YouTube Summaries */}
                  <div>
                    <p className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-3 flex items-center gap-2">
                      <BarChart3 className="w-3.5 h-3.5 text-amber-600" /> YouTube Summaries
                    </p>
                    {data.recent_activity.recent_youtube_summaries?.length > 0 ? (
                      <div className="space-y-2">
                        {data.recent_activity.recent_youtube_summaries.map((s) => (
                          <div key={s.id} className="bg-slate-50 rounded-lg p-3 border border-slate-100">
                            <div className="flex items-center gap-2 mb-1">
                              <span className="px-2 py-0.5 rounded-full bg-amber-50 text-amber-600 text-[10px] font-bold uppercase">{s.summary_type}</span>
                            </div>
                            <div className="flex items-center justify-between">
                              <span className="text-[10px] text-slate-500 font-mono">{s.model}</span>
                              <span className="text-[10px] text-slate-500">{timeAgo(s.created_at)}</span>
                            </div>
                          </div>
                        ))}
                      </div>
                    ) : <p className="text-xs text-slate-600 italic">No activity yet</p>}
                  </div>

                  {/* PDF Queries */}
                  <div>
                    <p className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-3 flex items-center gap-2">
                      <FileText className="w-3.5 h-3.5 text-blue-600" /> PDF Queries
                    </p>
                    {data.recent_activity.recent_pdf_queries?.length > 0 ? (
                      <div className="space-y-2">
                        {data.recent_activity.recent_pdf_queries.map((q) => (
                          <div key={q.id} className="bg-slate-50 rounded-lg p-3 border border-slate-100">
                            <p className="text-xs text-slate-800 mb-1 line-clamp-2">{q.question}</p>
                            <div className="flex items-center justify-between">
                              <span className="text-[10px] text-slate-500">Confidence: {q.confidence ? `${(q.confidence * 100).toFixed(0)}%` : 'N/A'}</span>
                              <span className="text-[10px] text-slate-500">{timeAgo(q.created_at)}</span>
                            </div>
                          </div>
                        ))}
                      </div>
                    ) : <p className="text-xs text-slate-600 italic">No activity yet</p>}
                  </div>
                </div>
              </motion.div>
            )}
          </AnimatePresence>
        </GlassCard>

        {/* ── Footer ────────────────────────────────────────── */}
        <div className="text-center py-6 text-xs text-slate-600">
          <p>{data.system.app_name} · Admin Panel · Auto-refreshes every 30s</p>
        </div>
      </div>
    </div>
  );
}
