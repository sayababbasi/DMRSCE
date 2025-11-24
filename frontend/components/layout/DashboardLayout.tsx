'use client';

import { useEffect } from 'react';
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
  const { isAuthenticated, setAuthenticated, setUser, initializeAuth, sidebarOpen } = useApp();

  useEffect(() => {
    const checkAuth = () => {
      const token = authService.getToken();
      const user = authService.getUser();
      
      if (!token || !user) {
        router.push('/auth/login');
        return;
      }
      
      setAuthenticated(true);
      setUser(user);
    };

    initializeAuth();
    checkAuth();
  }, [router, setAuthenticated, setUser, initializeAuth]);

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

