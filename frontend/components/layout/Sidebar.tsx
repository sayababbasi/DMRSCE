'use client';

import React from 'react';
import { useRouter, usePathname } from 'next/navigation';
import { motion } from 'framer-motion';
import {
  FileText,
  Video,
  LogOut,
  Menu,
  X,
  Sparkles,
  ChevronLeft,
  ChevronRight,
  ChevronDown,
  Play,
  StopCircle,
  MessageSquare,
  Shield,
  BookOpen,
  BrainCircuit,
  Code2,
  LayoutDashboard,
  BarChart3,
  Crown,
  CreditCard,
  Settings,
  User,
  HelpCircle,
} from 'lucide-react';
import { useApp } from '@/contexts/AppContext';
import { useSaaS } from '@/contexts/SaaSContext';
import { authService } from '@/services/auth';
import toast from 'react-hot-toast';

const workspaceItems = [
  { id: 'overview', label: 'Overview', icon: LayoutDashboard, path: '/dashboard' },
  { id: 'pdf', label: 'PDF Q&A', icon: FileText, path: '/dashboard/pdf' },
  { id: 'youtube', label: 'YouTube', icon: Video, path: '/dashboard/youtube' },
  { id: 'flashcards', label: 'Flashcards', icon: BookOpen, path: '/dashboard/flashcards' },
  { id: 'quiz', label: 'Adaptive Quiz', icon: BrainCircuit, path: '/dashboard/quiz' },
  { id: 'code', label: 'Code Review', icon: Code2, path: '/dashboard/code' },
];

const accountItems = [
  { id: 'usage', label: 'Usage & Analytics', icon: BarChart3, path: '/dashboard/usage' },
  { id: 'subscription', label: 'Subscription', icon: Crown, path: '/dashboard/subscription' },
  { id: 'billing', label: 'Billing', icon: CreditCard, path: '/dashboard/billing' },
  { id: 'settings', label: 'Settings', icon: Settings, path: '/dashboard/settings' },
  { id: 'profile', label: 'Profile', icon: User, path: '/dashboard/profile' },
  { id: 'help', label: 'Help & Support', icon: HelpCircle, path: '/dashboard/help' },
];

export const Sidebar = () => {
  const router = useRouter();
  const pathname = usePathname();
  const {
    sidebarOpen,
    setSidebarOpen,
    user,
    setAuthenticated,
    setUser,
    pdfHistory,
    videoHistory,
    isProcessing,
    processingType,
    cancelProcessing,
    closeChat,
    currentChatContext,
  } = useApp();
  const { currentPlan } = useSaaS();

  const [historyOpen, setHistoryOpen] = React.useState({ pdf: true, youtube: true });

  const toggleHistory = (type: 'pdf' | 'youtube') => {
    setHistoryOpen((prev) => ({ ...prev, [type]: !prev[type] }));
  };

  const handleLogout = async () => {
    try {
      await authService.logout();
      setAuthenticated(false);
      setUser(null);
      toast.success('Logged out successfully');
      router.push('/auth/login');
    } catch {
      setAuthenticated(false);
      setUser(null);
      router.push('/auth/login');
    }
  };

  const navigate = (path: string) => {
    router.push(path);
    if (typeof window !== 'undefined' && window.innerWidth < 1024) {
      setSidebarOpen(false);
    }
  };

  const isPathActive = (path: string) => {
    if (path === '/dashboard') return pathname === '/dashboard';
    return pathname === path || pathname.startsWith(`${path}/`);
  };

  return (
    <>
      {/* Mobile Overlay */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 bg-slate-900/75 backdrop-blur-sm z-40 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Sidebar */}
      <motion.aside
        initial={false}
        animate={{
          x: sidebarOpen ? 0 : -280,
        }}
        transition={{ type: 'spring', damping: 26, stiffness: 220 }}
        // @ts-ignore
        className={`fixed inset-y-0 left-0 z-50 w-64 bg-slate-900 border-r border-slate-800 text-slate-300 shadow-2xl ${
          sidebarOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <div className="flex flex-col h-full">
          {/* Header */}
          <div className="flex items-center justify-between px-4 py-3.5 border-b border-slate-800/90">
            <button
              onClick={() => navigate('/dashboard')}
              className="flex items-center bg-white rounded-xl px-3 py-1.5 shadow-sm hover:opacity-95 transition-opacity"
            >
              <img
                src="/dmrsce-logo.png"
                alt="DMRSCE"
                className="h-7 w-auto object-contain"
              />
            </button>
            <button
              onClick={() => setSidebarOpen(false)}
              className="lg:hidden p-2 hover:bg-slate-800 rounded-lg text-slate-400 hover:text-white transition-colors"
              aria-label="Close sidebar"
            >
              <X className="w-5 h-5" />
            </button>
          </div>

          {/* Navigation */}
          <nav className="flex-1 p-3.5 space-y-5 overflow-y-auto custom-scrollbar">
            {/* Workspace Apps */}
            <div className="space-y-1">
              <p className="px-3 text-[11px] font-semibold text-slate-500 uppercase tracking-wider mb-2">
                Workspace
              </p>
              {workspaceItems.map((item) => {
                const Icon = item.icon;
                const active = isPathActive(item.path);

                return (
                  <button
                    key={item.id}
                    onClick={() => navigate(item.path)}
                    className={`w-full flex items-center gap-3 px-3.5 py-2.5 rounded-xl transition-all duration-150 group ${
                      active
                        ? 'bg-indigo-600 text-white shadow-lg shadow-indigo-950/30'
                        : 'text-slate-400 hover:bg-slate-800/80 hover:text-slate-100'
                    }`}
                  >
                    <Icon
                      className={`w-4 h-4 flex-shrink-0 ${
                        active ? 'text-indigo-100' : 'text-slate-500 group-hover:text-slate-300'
                      }`}
                    />
                    <span className="font-medium text-sm">{item.label}</span>
                  </button>
                );
              })}
            </div>

            {/* SaaS & Account */}
            <div className="space-y-1">
              <p className="px-3 text-[11px] font-semibold text-slate-500 uppercase tracking-wider mb-2">
                Account &amp; Plan
              </p>
              {accountItems.map((item) => {
                const Icon = item.icon;
                const active = isPathActive(item.path);

                return (
                  <button
                    key={item.id}
                    onClick={() => navigate(item.path)}
                    className={`w-full flex items-center gap-3 px-3.5 py-2 rounded-xl transition-all duration-150 group ${
                      active
                        ? 'bg-indigo-600 text-white shadow-lg shadow-indigo-950/30'
                        : 'text-slate-400 hover:bg-slate-800/80 hover:text-slate-100'
                    }`}
                  >
                    <Icon
                      className={`w-4 h-4 flex-shrink-0 ${
                        active ? 'text-indigo-100' : 'text-slate-500 group-hover:text-slate-300'
                      }`}
                    />
                    <span className="font-medium text-xs sm:text-sm">{item.label}</span>
                  </button>
                );
              })}
            </div>

            {/* Admin Panel — visible only for admin users */}
            {user?.is_admin && (
              <div className="space-y-1">
                <p className="px-3 text-[11px] font-semibold text-slate-500 uppercase tracking-wider mb-2">
                  Administration
                </p>
                <button
                  onClick={() => navigate('/dashboard/admin')}
                  className={`w-full flex items-center gap-3 px-3.5 py-2.5 rounded-xl transition-all duration-150 group ${
                    pathname === '/dashboard/admin'
                      ? 'bg-gradient-to-r from-indigo-600 to-purple-600 text-white shadow-lg shadow-indigo-950/30'
                      : 'text-slate-400 hover:bg-slate-800/80 hover:text-slate-100'
                  }`}
                >
                  <Shield
                    className={`w-4 h-4 ${
                      pathname === '/dashboard/admin'
                        ? 'text-indigo-100'
                        : 'text-slate-500 group-hover:text-slate-300'
                    }`}
                  />
                  <span className="font-medium text-sm">Admin Panel</span>
                </button>
              </div>
            )}

            {/* History Sections */}
            {(videoHistory.length > 0 || pdfHistory.length > 0) && (
              <div className="space-y-3 pt-1">
                <p className="px-3 text-[11px] font-semibold text-slate-500 uppercase tracking-wider">
                  Recent Library
                </p>

                {videoHistory.length > 0 && (
                  <div>
                    <button
                      onClick={() => toggleHistory('youtube')}
                      className="w-full flex items-center justify-between px-3 py-1.5 text-slate-400 hover:text-slate-200 transition-colors"
                    >
                      <div className="flex items-center gap-2">
                        <Video className="w-3.5 h-3.5 text-rose-400" />
                        <span className="text-xs font-semibold">Videos ({videoHistory.length})</span>
                      </div>
                      <ChevronDown
                        className={`w-3.5 h-3.5 transition-transform ${
                          historyOpen.youtube ? 'rotate-180' : ''
                        }`}
                      />
                    </button>

                    {historyOpen.youtube && (
                      <div className="space-y-0.5 mt-1 pl-1">
                        {videoHistory.slice(0, 5).map((video: any) => (
                          <button
                            key={video.id}
                            onClick={() => navigate(`/dashboard/chat?video=${video.video_id}`)}
                            className="w-full text-left px-3 py-1.5 rounded-lg text-xs text-slate-400 hover:bg-slate-800/60 hover:text-indigo-300 truncate transition-colors flex items-center gap-2"
                            title={video.title}
                          >
                            <Play className="w-3 h-3 flex-shrink-0 text-slate-500" />
                            <span className="truncate">{video.title}</span>
                          </button>
                        ))}
                      </div>
                    )}
                  </div>
                )}

                {pdfHistory.length > 0 && (
                  <div>
                    <button
                      onClick={() => toggleHistory('pdf')}
                      className="w-full flex items-center justify-between px-3 py-1.5 text-slate-400 hover:text-slate-200 transition-colors"
                    >
                      <div className="flex items-center gap-2">
                        <FileText className="w-3.5 h-3.5 text-teal-400" />
                        <span className="text-xs font-semibold">PDFs ({pdfHistory.length})</span>
                      </div>
                      <ChevronDown
                        className={`w-3.5 h-3.5 transition-transform ${
                          historyOpen.pdf ? 'rotate-180' : ''
                        }`}
                      />
                    </button>

                    {historyOpen.pdf && (
                      <div className="space-y-0.5 mt-1 pl-1">
                        {pdfHistory.slice(0, 5).map((pdf: any) => (
                          <button
                            key={pdf.id}
                            onClick={() => navigate(`/dashboard/chat?pdf=${pdf.id}`)}
                            className="w-full text-left px-3 py-1.5 rounded-lg text-xs text-slate-400 hover:bg-slate-800/60 hover:text-indigo-300 truncate transition-colors flex items-center gap-2"
                            title={pdf.filename}
                          >
                            <FileText className="w-3 h-3 flex-shrink-0 text-slate-500" />
                            <span className="truncate">{pdf.filename}</span>
                          </button>
                        ))}
                      </div>
                    )}
                  </div>
                )}
              </div>
            )}
          </nav>

          {/* Active Task Navigator */}
          {(isProcessing || currentChatContext) && (
            <div className="p-3.5 border-t border-slate-800 bg-slate-900/90">
              <p className="px-1.5 text-[10px] font-semibold text-slate-500 mb-2 uppercase tracking-wider">
                Active Session
              </p>

              {isProcessing && (
                <div className="mb-2.5 bg-slate-800/70 rounded-xl p-3 border border-indigo-500/30">
                  <div className="flex items-center justify-between mb-2">
                    <span className="text-xs font-medium text-indigo-300 flex items-center gap-1.5">
                      <span className="w-1.5 h-1.5 rounded-full bg-indigo-400 animate-pulse" />
                      Processing {processingType === 'video' ? 'Video' : 'PDF'}...
                    </span>
                  </div>
                  <button
                    onClick={cancelProcessing}
                    className="w-full flex items-center justify-center gap-2 px-3 py-1.5 bg-rose-500/15 hover:bg-rose-500/25 text-rose-300 rounded-lg text-xs font-medium transition-colors"
                  >
                    <StopCircle className="w-3.5 h-3.5" />
                    Cancel
                  </button>
                </div>
              )}

              {currentChatContext && !isProcessing && (
                <div className="bg-slate-800/70 rounded-xl p-3 border border-slate-700/60">
                  <div className="flex items-center gap-2 mb-2 text-xs text-slate-300">
                    <MessageSquare className="w-3.5 h-3.5 text-emerald-400 flex-shrink-0" />
                    <span className="truncate">
                      {currentChatContext.videoId
                        ? 'Video Chat Active'
                        : currentChatContext.codeId
                        ? 'Code Review Active'
                        : 'PDF Chat Active'}
                    </span>
                  </div>
                  <button
                    onClick={closeChat}
                    className="w-full flex items-center justify-center gap-2 px-3 py-1.5 bg-slate-700 hover:bg-slate-600 text-slate-200 rounded-lg text-xs font-medium transition-colors"
                  >
                    Clear Context
                  </button>
                </div>
              )}
            </div>
          )}

          {/* User & Plan Footer */}
          <div className="p-3.5 border-t border-slate-800 bg-slate-900/60 space-y-2.5">
            <button
              onClick={() => navigate('/dashboard/profile')}
              className="w-full p-2.5 bg-slate-800/60 hover:bg-slate-800 rounded-xl border border-slate-700/60 flex items-center gap-3 text-left transition-colors"
            >
              <div className="w-9 h-9 rounded-xl bg-indigo-500/20 flex items-center justify-center text-indigo-300 font-bold text-xs border border-indigo-500/30 flex-shrink-0">
                {user?.username?.[0]?.toUpperCase() || 'U'}
              </div>
              <div className="flex-1 min-w-0">
                <p className="font-semibold text-slate-100 truncate text-sm">
                  {user?.username || 'User'}
                </p>
                <p className="text-[11px] text-indigo-300 font-medium truncate">
                  {currentPlan.name} Plan (Preview)
                </p>
              </div>
            </button>
            <button
              onClick={handleLogout}
              className="w-full flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-rose-400 hover:bg-rose-500/10 hover:text-rose-300 transition-colors text-xs sm:text-sm font-medium"
            >
              <LogOut className="w-4 h-4" />
              <span>Sign Out</span>
            </button>
          </div>
        </div>
      </motion.aside>
    </>
  );
};

export const SidebarToggle = () => {
  const { sidebarOpen, setSidebarOpen } = useApp();
  const [mounted, setMounted] = React.useState(false);

  React.useEffect(() => {
    setMounted(true);
  }, []);

  if (!mounted) {
    return null;
  }

  return (
    <>
      <button
        onClick={() => setSidebarOpen(!sidebarOpen)}
        className="fixed top-4 right-4 z-50 p-2.5 bg-slate-900 border border-slate-700/50 rounded-xl shadow-lg hover:shadow-xl transition-all lg:hidden text-slate-300"
        aria-label={sidebarOpen ? 'Close sidebar' : 'Open sidebar'}
      >
        {sidebarOpen ? <X className="w-6 h-6" /> : <Menu className="w-6 h-6" />}
      </button>

      <button
        onClick={() => setSidebarOpen(!sidebarOpen)}
        className="hidden lg:flex fixed top-4 right-4 z-50 p-2 bg-white border border-slate-200 rounded-lg shadow-sm hover:shadow-md transition-all text-slate-400 hover:text-slate-600"
        aria-label={sidebarOpen ? 'Close sidebar' : 'Open sidebar'}
      >
        {sidebarOpen ? <ChevronLeft className="w-5 h-5" /> : <ChevronRight className="w-5 h-5" />}
      </button>
    </>
  );
};
