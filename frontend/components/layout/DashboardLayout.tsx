'use client';

import { useEffect, useRef } from 'react';
import { useRouter } from 'next/navigation';
import { Sidebar, SidebarToggle } from './Sidebar';
import { useApp } from '@/contexts/AppContext';
import { authService } from '@/services/auth';

export default function DashboardLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const router = useRouter();
  const { isAuthenticated, initializeAuth, sidebarOpen } = useApp();
  const hasCheckedAuth = useRef(false);

  useEffect(() => {
    // Only check auth once on mount
    if (hasCheckedAuth.current) return;
    hasCheckedAuth.current = true;
    
    const checkAuth = async () => {
      const token = authService.getToken();
      
      if (!token) {
        router.push('/auth/login');
        return;
      }
      
      // initializeAuth already handles setting authenticated and fetching user
      await initializeAuth();
    };

    checkAuth();
  }, [router, initializeAuth]);

  if (!isAuthenticated) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-gray-50 to-gray-100">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600"></div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-50 to-gray-100">
      <SidebarToggle />
      <div className="flex min-h-screen">
        <Sidebar />
        <main className={`flex-1 transition-all duration-300 ${sidebarOpen ? 'lg:ml-64' : 'lg:ml-0'}`}>
          <div className="p-3 sm:p-4 md:p-5 lg:p-6 xl:p-8 w-full">
            {children}
          </div>
        </main>
      </div>
    </div>
  );
}

