'use client';

import React, { useState, useRef, useEffect } from 'react';
import { usePathname, useRouter } from 'next/navigation';
import {
  Menu,
  Bell,
  Search,
  Sparkles,
  CheckCheck,
  Trash2,
  User,
  Settings,
  CreditCard,
  HelpCircle,
  BarChart3,
  Crown,
  LogOut,
  FileText,
  Video,
  X,
  PanelLeftClose,
  PanelLeftOpen,
  ChevronRight,
} from 'lucide-react';
import { useApp } from '@/contexts/AppContext';
import { useSaaS } from '@/contexts/SaaSContext';
import { authService } from '@/services/auth';
import toast from 'react-hot-toast';

const ROUTE_META: Array<{ match: string; title: string; subtitle: string }> = [
  { match: '/dashboard/pdf', title: 'Document Library', subtitle: 'Upload & query academic PDFs' },
  { match: '/dashboard/youtube/', title: 'Video Workspace', subtitle: 'Playback, transcript & Q&A' },
  { match: '/dashboard/youtube', title: 'Video Intelligence', subtitle: 'Process & analyze YouTube lectures' },
  { match: '/dashboard/chat', title: 'AI Chat Workspace', subtitle: 'Grounded multimodal retrieval' },
  { match: '/dashboard/summary', title: 'AI Summaries', subtitle: 'Multi-depth insights & voice playback' },
  { match: '/dashboard/flashcards', title: 'Flashcard Studio', subtitle: 'Leitner spaced repetition decks' },
  { match: '/dashboard/quiz', title: 'Adaptive Quiz', subtitle: 'AI-generated comprehension checks' },
  { match: '/dashboard/code', title: 'Code Review Studio', subtitle: 'Monaco editor & AI diagnostics' },
  { match: '/dashboard/usage', title: 'Usage & Analytics', subtitle: 'Workspace telemetry & quotas' },
  { match: '/dashboard/subscription', title: 'Subscription & Plans', subtitle: 'UI-only plan & feature preview' },
  { match: '/dashboard/billing', title: 'Billing & Invoices', subtitle: 'Demo payment & invoice preview' },
  { match: '/dashboard/settings', title: 'Workspace Settings', subtitle: 'Preferences & local AI controls' },
  { match: '/dashboard/profile', title: 'Account Profile', subtitle: 'Identity & workspace summary' },
  { match: '/dashboard/help', title: 'Help & Support', subtitle: 'Guides, shortcuts & support preview' },
  { match: '/dashboard/admin', title: 'Admin Control Panel', subtitle: 'System health, models & RAG metrics' },
  { match: '/dashboard', title: 'Workspace Overview', subtitle: 'Command center for your local AI research' },
];

export const TopHeader: React.FC = () => {
  const pathname = usePathname();
  const router = useRouter();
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
  } = useApp();
  const {
    currentPlan,
    notifications,
    unreadCount,
    markNotificationRead,
    markAllNotificationsRead,
    clearNotifications,
  } = useSaaS();

  const [notifOpen, setNotifOpen] = useState(false);
  const [userMenuOpen, setUserMenuOpen] = useState(false);
  const [searchOpen, setSearchOpen] = useState(false);
  const [searchTerm, setSearchTerm] = useState('');

  const notifRef = useRef<HTMLDivElement>(null);
  const userRef = useRef<HTMLDivElement>(null);

  const meta =
    ROUTE_META.find((r) => pathname === r.match || (r.match !== '/dashboard' && pathname.startsWith(r.match))) ||
    ROUTE_META[ROUTE_META.length - 1];

  useEffect(() => {
    const onClickOutside = (e: MouseEvent) => {
      if (notifRef.current && !notifRef.current.contains(e.target as Node)) {
        setNotifOpen(false);
      }
      if (userRef.current && !userRef.current.contains(e.target as Node)) {
        setUserMenuOpen(false);
      }
    };
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        setSearchOpen((prev) => !prev);
      }
      if (e.key === 'Escape') {
        setSearchOpen(false);
        setNotifOpen(false);
        setUserMenuOpen(false);
      }
    };
    document.addEventListener('mousedown', onClickOutside);
    window.addEventListener('keydown', onKeyDown);
    return () => {
      document.removeEventListener('mousedown', onClickOutside);
      window.removeEventListener('keydown', onKeyDown);
    };
  }, []);

  const handleLogout = async () => {
    try {
      await authService.logout();
    } finally {
      setAuthenticated(false);
      setUser(null);
      toast.success('Logged out successfully');
      router.push('/auth/login');
    }
  };

  const quickNavItems = [
    { label: 'Workspace Overview', path: '/dashboard', category: 'Workspace' },
    { label: 'PDF Document Library', path: '/dashboard/pdf', category: 'Workspace' },
    { label: 'YouTube Video Intelligence', path: '/dashboard/youtube', category: 'Workspace' },
    { label: 'Flashcards Studio', path: '/dashboard/flashcards', category: 'Study' },
    { label: 'Adaptive Quiz', path: '/dashboard/quiz', category: 'Study' },
    { label: 'Code Review Studio', path: '/dashboard/code', category: 'Developer' },
    { label: 'Usage & Analytics', path: '/dashboard/usage', category: 'SaaS' },
    { label: 'Subscription & Plans', path: '/dashboard/subscription', category: 'SaaS' },
    { label: 'Billing & Demo Invoices', path: '/dashboard/billing', category: 'SaaS' },
    { label: 'Workspace Settings', path: '/dashboard/settings', category: 'Account' },
    { label: 'Profile', path: '/dashboard/profile', category: 'Account' },
    { label: 'Help & Support', path: '/dashboard/help', category: 'Account' },
  ];

  const q = searchTerm.trim().toLowerCase();
  const filteredNav = quickNavItems.filter((item) => item.label.toLowerCase().includes(q));
  const filteredPdfs = pdfHistory
    .filter((p: any) => (p.filename || '').toLowerCase().includes(q))
    .slice(0, 4);
  const filteredVideos = videoHistory
    .filter((v: any) => (v.title || '').toLowerCase().includes(q))
    .slice(0, 4);

  return (
    <>
      <header className="sticky top-0 z-30 bg-white/85 backdrop-blur-md border-b border-slate-200/80 px-4 sm:px-6 py-3">
        <div className="flex items-center justify-between gap-3">
          {/* Left: Sidebar Toggle + Route Title */}
          <div className="flex items-center gap-3 min-w-0">
            <button
              onClick={() => setSidebarOpen(!sidebarOpen)}
              className="p-2 rounded-xl border border-slate-200 bg-white hover:bg-slate-50 text-slate-600 hover:text-indigo-600 transition-colors flex-shrink-0"
              aria-label={sidebarOpen ? 'Collapse sidebar' : 'Open sidebar'}
              title={sidebarOpen ? 'Collapse sidebar' : 'Expand sidebar'}
            >
              <Menu className="w-5 h-5 lg:hidden" />
              {sidebarOpen ? (
                <PanelLeftClose className="w-5 h-5 hidden lg:block" />
              ) : (
                <PanelLeftOpen className="w-5 h-5 hidden lg:block" />
              )}
            </button>

            <div className="min-w-0">
              <div className="flex items-center gap-1.5 text-[11px] font-medium text-slate-400">
                <span>D-MRSCE</span>
                <ChevronRight className="w-3 h-3" />
                <span className="text-indigo-600 font-semibold truncate">{meta.title}</span>
              </div>
              <p className="text-xs text-slate-500 truncate hidden sm:block">{meta.subtitle}</p>
            </div>
          </div>

          {/* Right: Quick Search, Processing Pill, Plan Pill, Notifications, User */}
          <div className="flex items-center gap-2 sm:gap-2.5 flex-shrink-0">
            {isProcessing && (
              <div className="hidden md:inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-indigo-50 border border-indigo-200 text-indigo-700 text-xs font-semibold">
                <span className="w-2 h-2 rounded-full bg-indigo-600 animate-ping" />
                Processing {processingType === 'video' ? 'Video' : 'PDF'}...
              </div>
            )}

            {/* Quick Search Button */}
            <button
              onClick={() => setSearchOpen(true)}
              className="inline-flex items-center gap-2 px-3 py-1.5 rounded-xl border border-slate-200 bg-slate-50/80 hover:bg-white hover:border-indigo-200 text-slate-500 hover:text-slate-700 text-xs font-medium transition-all"
              title="Quick jump (Ctrl+K)"
            >
              <Search className="w-3.5 h-3.5" />
              <span className="hidden md:inline">Quick jump...</span>
              <kbd className="hidden lg:inline-block px-1.5 py-0.5 text-[10px] font-mono bg-white border border-slate-200 rounded text-slate-400">
                Ctrl K
              </kbd>
            </button>

            {/* Plan Pill */}
            <button
              onClick={() => router.push('/dashboard/subscription')}
              className="hidden sm:inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-indigo-50 hover:bg-indigo-100 border border-indigo-200/80 text-indigo-700 text-xs font-semibold transition-colors"
              title="UI Plan Preview"
            >
              <Crown className="w-3.5 h-3.5 text-indigo-600" />
              <span>{currentPlan.name}</span>
              <span className="text-[10px] px-1.5 py-0.2 rounded bg-white/80 text-indigo-600 font-bold">
                Preview
              </span>
            </button>

            {/* Notifications */}
            <div className="relative" ref={notifRef}>
              <button
                onClick={() => setNotifOpen(!notifOpen)}
                className="relative p-2 rounded-xl border border-slate-200 bg-white hover:bg-slate-50 text-slate-600 hover:text-indigo-600 transition-colors"
                aria-label="Notifications"
              >
                <Bell className="w-4 h-4" />
                {unreadCount > 0 && (
                  <span className="absolute -top-1 -right-1 w-4 h-4 rounded-full bg-rose-500 text-white text-[10px] font-bold flex items-center justify-center shadow-sm">
                    {unreadCount > 9 ? '9+' : unreadCount}
                  </span>
                )}
              </button>

              {notifOpen && (
                <div className="absolute right-0 mt-2 w-80 sm:w-96 bg-white rounded-2xl shadow-2xl border border-slate-200 overflow-hidden z-50">
                  <div className="px-4 py-3 border-b border-slate-100 flex items-center justify-between bg-slate-50/70">
                    <div>
                      <h3 className="text-sm font-bold text-slate-900">Notifications</h3>
                      <p className="text-[11px] text-slate-500">{unreadCount} unread updates</p>
                    </div>
                    <div className="flex items-center gap-1">
                      <button
                        onClick={markAllNotificationsRead}
                        className="p-1.5 text-xs font-medium text-indigo-600 hover:bg-indigo-50 rounded-lg"
                        title="Mark all read"
                      >
                        <CheckCheck className="w-4 h-4" />
                      </button>
                      <button
                        onClick={clearNotifications}
                        className="p-1.5 text-xs font-medium text-slate-400 hover:text-rose-600 hover:bg-rose-50 rounded-lg"
                        title="Clear all"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </div>
                  </div>
                  <div className="max-h-80 overflow-y-auto divide-y divide-slate-100">
                    {notifications.length === 0 ? (
                      <div className="py-10 text-center text-xs text-slate-500">
                        No notifications right now.
                      </div>
                    ) : (
                      notifications.map((n) => (
                        <div
                          key={n.id}
                          onClick={() => {
                            markNotificationRead(n.id);
                            if (n.href) {
                              router.push(n.href);
                              setNotifOpen(false);
                            }
                          }}
                          className={`p-3.5 cursor-pointer hover:bg-slate-50 transition-colors ${
                            !n.read ? 'bg-indigo-50/35' : ''
                          }`}
                        >
                          <div className="flex items-start justify-between gap-2 mb-1">
                            <p className="text-xs font-semibold text-slate-900 flex items-center gap-1.5">
                              {!n.read && <span className="w-1.5 h-1.5 rounded-full bg-indigo-600" />}
                              {n.title}
                            </p>
                            {n.isDemo && (
                              <span className="text-[9px] font-bold uppercase px-1.5 py-0.5 rounded bg-slate-100 text-slate-600">
                                Demo
                              </span>
                            )}
                          </div>
                          <p className="text-xs text-slate-600 leading-relaxed">{n.description}</p>
                          <p className="text-[10px] text-slate-400 mt-1">{n.time}</p>
                        </div>
                      ))
                    )}
                  </div>
                </div>
              )}
            </div>

            {/* User Menu */}
            <div className="relative" ref={userRef}>
              <button
                onClick={() => setUserMenuOpen(!userMenuOpen)}
                className="flex items-center gap-2 pl-1.5 pr-2.5 py-1 rounded-xl border border-slate-200 bg-white hover:bg-slate-50 transition-colors"
              >
                <div className="w-7 h-7 rounded-lg bg-gradient-to-br from-indigo-600 to-violet-600 text-white font-bold text-xs flex items-center justify-center">
                  {user?.username?.[0]?.toUpperCase() || 'U'}
                </div>
                <span className="text-xs font-semibold text-slate-700 hidden sm:inline max-w-[100px] truncate">
                  {user?.username || 'User'}
                </span>
              </button>

              {userMenuOpen && (
                <div className="absolute right-0 mt-2 w-60 bg-white rounded-2xl shadow-2xl border border-slate-200 overflow-hidden z-50">
                  <div className="px-4 py-3 border-b border-slate-100 bg-slate-50/70">
                    <p className="text-sm font-bold text-slate-900 truncate">
                      {user?.username || 'User'}
                    </p>
                    <p className="text-xs text-slate-500 truncate">{user?.email || 'Local account'}</p>
                  </div>
                  <div className="p-1.5 space-y-0.5 text-xs font-medium text-slate-700">
                    {[
                      { icon: User, label: 'Profile', path: '/dashboard/profile' },
                      { icon: BarChart3, label: 'Usage & Analytics', path: '/dashboard/usage' },
                      { icon: Crown, label: 'Subscription Preview', path: '/dashboard/subscription' },
                      { icon: CreditCard, label: 'Billing & Demo Invoices', path: '/dashboard/billing' },
                      { icon: Settings, label: 'Settings', path: '/dashboard/settings' },
                      { icon: HelpCircle, label: 'Help & Support', path: '/dashboard/help' },
                    ].map((item) => (
                      <button
                        key={item.path}
                        onClick={() => {
                          setUserMenuOpen(false);
                          router.push(item.path);
                        }}
                        className="w-full flex items-center gap-2.5 px-3 py-2 rounded-xl hover:bg-slate-100 hover:text-indigo-600 transition-colors text-left"
                      >
                        <item.icon className="w-4 h-4 text-slate-400" />
                        <span>{item.label}</span>
                      </button>
                    ))}
                  </div>
                  <div className="p-1.5 border-t border-slate-100">
                    <button
                      onClick={handleLogout}
                      className="w-full flex items-center gap-2.5 px-3 py-2 rounded-xl text-rose-600 hover:bg-rose-50 text-xs font-semibold transition-colors"
                    >
                      <LogOut className="w-4 h-4" />
                      <span>Sign Out</span>
                    </button>
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
      </header>

      {/* Quick Jump Modal */}
      {searchOpen && (
        <div
          className="fixed inset-0 z-50 bg-slate-900/60 backdrop-blur-sm flex items-start justify-center pt-20 p-4"
          onClick={() => setSearchOpen(false)}
        >
          <div
            className="bg-white rounded-2xl shadow-2xl border border-slate-200 max-w-xl w-full overflow-hidden"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center gap-3 px-4 py-3.5 border-b border-slate-100">
              <Search className="w-4 h-4 text-slate-400" />
              <input
                autoFocus
                type="text"
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                placeholder="Jump to a workspace page, PDF, or video..."
                className="flex-1 text-sm text-slate-900 placeholder:text-slate-400 outline-none bg-transparent"
              />
              <button
                onClick={() => setSearchOpen(false)}
                className="p-1 text-slate-400 hover:text-slate-600 rounded-lg"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="max-h-96 overflow-y-auto p-3 space-y-4">
              {filteredNav.length > 0 && (
                <div>
                  <p className="px-2 text-[10px] font-bold uppercase tracking-wider text-slate-400 mb-1.5">
                    Pages
                  </p>
                  <div className="space-y-1">
                    {filteredNav.map((item) => (
                      <button
                        key={item.path}
                        onClick={() => {
                          router.push(item.path);
                          setSearchOpen(false);
                          setSearchTerm('');
                        }}
                        className="w-full flex items-center justify-between px-3 py-2 rounded-xl hover:bg-indigo-50 text-left text-sm text-slate-700 hover:text-indigo-700 transition-colors"
                      >
                        <span className="font-medium flex items-center gap-2">
                          <Sparkles className="w-3.5 h-3.5 text-indigo-500" />
                          {item.label}
                        </span>
                        <span className="text-[11px] text-slate-400">{item.category}</span>
                      </button>
                    ))}
                  </div>
                </div>
              )}

              {filteredPdfs.length > 0 && (
                <div>
                  <p className="px-2 text-[10px] font-bold uppercase tracking-wider text-slate-400 mb-1.5">
                    Your PDFs
                  </p>
                  <div className="space-y-1">
                    {filteredPdfs.map((pdf: any) => (
                      <button
                        key={pdf.id}
                        onClick={() => {
                          router.push(`/dashboard/chat?pdf=${pdf.id}`);
                          setSearchOpen(false);
                          setSearchTerm('');
                        }}
                        className="w-full flex items-center gap-2.5 px-3 py-2 rounded-xl hover:bg-teal-50 text-left text-sm text-slate-700 hover:text-teal-700"
                      >
                        <FileText className="w-4 h-4 text-teal-600 flex-shrink-0" />
                        <span className="truncate">{pdf.filename}</span>
                      </button>
                    ))}
                  </div>
                </div>
              )}

              {filteredVideos.length > 0 && (
                <div>
                  <p className="px-2 text-[10px] font-bold uppercase tracking-wider text-slate-400 mb-1.5">
                    Your Videos
                  </p>
                  <div className="space-y-1">
                    {filteredVideos.map((v: any) => (
                      <button
                        key={v.id}
                        onClick={() => {
                          router.push(`/dashboard/chat?video=${v.video_id}`);
                          setSearchOpen(false);
                          setSearchTerm('');
                        }}
                        className="w-full flex items-center gap-2.5 px-3 py-2 rounded-xl hover:bg-rose-50 text-left text-sm text-slate-700 hover:text-rose-700"
                      >
                        <Video className="w-4 h-4 text-rose-500 flex-shrink-0" />
                        <span className="truncate">{v.title}</span>
                      </button>
                    ))}
                  </div>
                </div>
              )}

              {filteredNav.length === 0 && filteredPdfs.length === 0 && filteredVideos.length === 0 && (
                <p className="text-center py-8 text-xs text-slate-400">
                  No matching pages or resources found.
                </p>
              )}
            </div>
          </div>
        </div>
      )}
    </>
  );
};
