'use client';

import React from 'react';
import { useRouter, usePathname } from 'next/navigation';
import { motion } from 'framer-motion';
import { 
  MessageSquare, 
  FileText, 
  Youtube, 
  FileCheck, 
  LogOut, 
  Menu,
  X,
  Sparkles,
  ChevronLeft,
  ChevronRight
} from 'lucide-react';
import { useApp } from '@/contexts/AppContext';
import { authService } from '@/services/auth';
import toast from 'react-hot-toast';

const menuItems = [
  { id: 'chat', label: 'Chat', icon: MessageSquare, path: '/dashboard' },
  { id: 'pdf', label: 'PDF Q&A', icon: FileText, path: '/dashboard/pdf' },
  { id: 'youtube', label: 'YouTube', icon: Youtube, path: '/dashboard/youtube' },
  { id: 'summary', label: 'Summaries', icon: FileCheck, path: '/dashboard/summary' },
];

export const Sidebar = () => {
  const router = useRouter();
  const pathname = usePathname();
  const { sidebarOpen, setSidebarOpen, user, setAuthenticated, setUser } = useApp();

  const handleLogout = () => {
    authService.logout();
    setAuthenticated(false);
    setUser(null);
    toast.success('Logged out successfully');
    router.push('/auth/login');
  };

  const activeItem = menuItems.find(item => pathname === item.path)?.id || 'chat';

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
        className={`fixed lg:fixed inset-y-0 left-0 z-50 w-70 lg:w-64 bg-gradient-to-br from-primary-900 via-primary-800 to-primary-900 text-white shadow-2xl lg:shadow-lg ${
          sidebarOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'
        }`}
      >
        <div className="flex flex-col h-full">
          {/* Header */}
          <div className="flex items-center justify-between p-6 border-b border-primary-700">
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

          {/* Navigation */}
          <nav className="flex-1 p-4 space-y-2 overflow-y-auto">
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
                  className={`w-full flex items-center gap-3 px-4 py-3 rounded-lg transition-all duration-200 ${
                    isActive
                      ? 'bg-white text-primary-900 shadow-lg'
                      : 'text-primary-100 hover:bg-primary-700 hover:text-white'
                  }`}
                >
                  <Icon className="w-5 h-5" />
                  <span className="font-medium">{item.label}</span>
                </motion.button>
              );
            })}
          </nav>

          {/* User Section */}
          <div className="p-4 border-t border-primary-700">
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
      {/* Mobile Toggle Button - Moved to top-right to avoid covering content */}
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

      {/* Desktop Toggle Button - Moved to top-right to avoid covering heading */}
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

