'use client';

import React, { useEffect, useState } from 'react';
import { useRouter, usePathname } from 'next/navigation';
import { motion } from 'framer-motion';
import {
  FileText,
  Youtube,
  LogOut,
  Menu,
  X,
  Sparkles,
  ChevronLeft,
  ChevronRight,
  Clock,
  PlayCircle
} from 'lucide-react';
import { useApp } from '@/contexts/AppContext';
import { authService } from '@/services/auth';
import { historyAPI, HistoryItem } from '@/services/history';
import toast from 'react-hot-toast';

const menuItems = [
  { id: 'pdf', label: 'PDF Q&A', icon: FileText, path: '/dashboard/pdf' },
  { id: 'youtube', label: 'YouTube', icon: Youtube, path: '/dashboard/youtube' },
];

export const Sidebar = () => {
  const router = useRouter();
  const pathname = usePathname();
  const { sidebarOpen, setSidebarOpen, user, setAuthenticated, setUser, refreshHistoryTrigger } = useApp();
  const [historyItems, setHistoryItems] = useState<HistoryItem[]>([]);
  const [loadingHistory, setLoadingHistory] = useState(false);

  useEffect(() => {
    if (user) {
      loadHistory();
    }
  }, [user, pathname, refreshHistoryTrigger]); // Reload history when path changes or refresh triggered

  const loadHistory = async () => {
    try {
      setLoadingHistory(true);
      const response = await historyAPI.getRecent(20);
      setHistoryItems(response.data);
    } catch (error) {
      console.error('Failed to load history:', error);
    } finally {
      setLoadingHistory(false);
    }
  };

  const handleLogout = async () => {
    try {
      await authService.logout();
      setAuthenticated(false);
      setUser(null);
      toast.success('Logged out successfully');
      router.push('/auth/login');
    } catch (error) {
      setAuthenticated(false);
      setUser(null);
      router.push('/auth/login');
    }
  };

  const handleHistoryClick = (item: HistoryItem) => {
    if (item.type === 'youtube' && item.video_id) {
      // Navigate with query param for highlighting
      router.push(`/dashboard/youtube?id=${item.video_id}`);
      if (window.innerWidth < 1024) {
        setSidebarOpen(false);
      }
    } else if (item.type === 'pdf') {
      // Placeholder for PDF navigation
      router.push(`/dashboard/pdf?id=${item.id}`);
      if (window.innerWidth < 1024) {
        setSidebarOpen(false);
      }
    }
  };

  const activeItem = menuItems.find(item => pathname === item.path)?.id || null;

  return (
    <>
      {/* Mobile Overlay */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 bg-black bg-opacity-50 z-40 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Sidebar */}
      <motion.aside
        initial={false}
        animate={{
          x: sidebarOpen ? 0 : -280,
        }}
        transition={{ type: 'spring', damping: 25, stiffness: 200 }}
        className={`fixed lg:fixed inset-y-0 left-0 z-50 w-70 lg:w-64 bg-gradient-to-br from-primary-900 via-primary-800 to-primary-900 text-white shadow-2xl lg:shadow-lg ${sidebarOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'
          }`}
      >
        <div className="flex flex-col h-full">
          {/* Header (Fixed) */}
          <div className="flex items-center justify-between p-6 border-b border-primary-700 flex-shrink-0">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 bg-white rounded-lg flex items-center justify-center">
                <Sparkles className="w-6 h-6 text-primary-600" />
              </div>
              <div>
                <h2 className="font-bold text-lg">D-MRSCE</h2>
                <p className="text-xs text-primary-300">AI Research Assistant</p>
              </div>
            </div>
            <button
              onClick={() => setSidebarOpen(false)}
              className="lg:hidden p-2 hover:bg-primary-700 rounded-lg"
            >
              <X className="w-5 h-5" />
            </button>
          </div>

          {/* Navigation (Fixed Top Section) */}
          <div className="p-4 space-y-2 flex-shrink-0">
            {menuItems.map((item) => {
              const Icon = item.icon;
              const isActive = activeItem === item.id;

              return (
                <motion.button
                  key={item.id}
                  whileHover={{ x: 4 }}
                  whileTap={{ scale: 0.98 }}
                  onClick={() => {
                    router.push(item.path);
                    if (window.innerWidth < 1024) {
                      setSidebarOpen(false);
                    }
                  }}
                  className={`w-full flex items-center gap-3 px-4 py-3 rounded-lg transition-all duration-200 ${isActive
                    ? 'bg-white text-primary-900 shadow-lg'
                    : 'text-primary-100 hover:bg-primary-700 hover:text-white'
                    }`}
                >
                  <Icon className="w-5 h-5" />
                  <span className="font-medium">{item.label}</span>
                </motion.button>
              );
            })}
          </div>

          {/* History Section (Scrollable Middle) */}
          <div className="flex-1 overflow-y-auto px-4 py-2 border-t border-primary-700/50 custom-scrollbar">
            <div className="mb-2 flex items-center gap-2 text-primary-300 px-2">
              <Clock className="w-4 h-4" />
              <span className="text-xs font-semibold uppercase tracking-wider">Recent History</span>
            </div>

            {loadingHistory ? (
              <div className="flex justify-center p-4">
                <div className="w-5 h-5 border-2 border-primary-400 border-t-transparent rounded-full animate-spin"></div>
              </div>
            ) : historyItems.length === 0 ? (
              <p className="text-xs text-primary-400 px-2 py-2">No active history yet.</p>
            ) : (
              <div className="space-y-1">
                {historyItems.map((item) => (
                  <button
                    key={`${item.type}-${item.id}`}
                    onClick={() => handleHistoryClick(item)}
                    className="w-full text-left px-3 py-2 rounded-md hover:bg-primary-700/50 group transition-all duration-200"
                  >
                    <div className="flex items-center gap-2 text-primary-100 group-hover:text-white">
                      {item.type === 'youtube' ? (
                        <Youtube className="w-3.5 h-3.5 flex-shrink-0 text-red-400" />
                      ) : (
                        <FileText className="w-3.5 h-3.5 flex-shrink-0 text-blue-400" />
                      )}
                      <span className="text-sm truncate leading-tight line-clamp-1 w-full" title={item.title}>
                        {item.title}
                      </span>
                    </div>
                  </button>
                ))}
              </div>
            )}
          </div>

          {/* User Section (Fixed Bottom) */}
          <div className="p-4 border-t border-primary-700 flex-shrink-0 bg-primary-900 z-10">
            <div className="mb-4 p-3 bg-primary-700/50 rounded-lg">
              <p className="text-sm text-primary-200">Logged in as</p>
              <p className="font-semibold text-white">{user?.username || 'User'}</p>
            </div>
            <button
              onClick={handleLogout}
              className="w-full flex items-center gap-3 px-4 py-3 rounded-lg text-primary-100 hover:bg-primary-700 hover:text-white transition-colors"
            >
              <LogOut className="w-5 h-5" />
              <span className="font-medium">Logout</span>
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
      {/* Mobile Toggle Button */}
      <button
        onClick={() => setSidebarOpen(!sidebarOpen)}
        className="lg:hidden fixed top-4 right-4 z-50 p-2 bg-white rounded-lg shadow-lg hover:shadow-xl transition-all hover:scale-105"
        aria-label={sidebarOpen ? "Close sidebar" : "Open sidebar"}
      >
        {sidebarOpen ? (
          <X className="w-6 h-6 text-gray-700" />
        ) : (
          <Menu className="w-6 h-6 text-gray-700" />
        )}
      </button>

      {/* Desktop Toggle Button */}
      <button
        onClick={() => setSidebarOpen(!sidebarOpen)}
        className="hidden lg:flex fixed top-4 right-4 z-50 p-2 bg-white rounded-lg shadow-lg hover:shadow-xl transition-all hover:scale-105"
        aria-label={sidebarOpen ? "Close sidebar" : "Open sidebar"}
      >
        {sidebarOpen ? (
          <ChevronLeft className="w-5 h-5 text-gray-700" />
        ) : (
          <ChevronRight className="w-5 h-5 text-gray-700" />
        )}
      </button>
    </>
  );
};
