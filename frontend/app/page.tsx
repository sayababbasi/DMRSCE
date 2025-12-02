'use client';

import { useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { useApp } from '@/contexts/AppContext';
import { authService } from '@/services/auth';

export default function Home() {
  const router = useRouter();
  const { isAuthenticated, setAuthenticated, setUser } = useApp();

  useEffect(() => {
    const checkAuth = () => {
      const token = authService.getToken();
      
      if (token) {
        setAuthenticated(true);
        // User will be fetched from API if needed
        router.push('/dashboard');
      } else {
        router.push('/auth/login');
      }
    };

    checkAuth();
  }, [router, setAuthenticated]);

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-primary-50 via-white to-secondary-50">
      <div className="text-center">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600 mx-auto"></div>
        <p className="mt-4 text-gray-600">Loading...</p>
      </div>
    </div>
  );
}
