'use client';

import { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import Link from 'next/link';
import { motion } from 'framer-motion';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { authService } from '@/services/auth';
import { useApp } from '@/contexts/AppContext';
import toast from 'react-hot-toast';
import { BookOpen, Sparkles } from 'lucide-react';

export default function LoginPage() {
  const router = useRouter();
  const { setAuthenticated, setUser, isAuthenticated, initializeAuth } = useApp();
  const [formData, setFormData] = useState({ username: '', password: '' });
  const [isLoading, setIsLoading] = useState(false);
  const [isChecking, setIsChecking] = useState(true);

  useEffect(() => {
    initializeAuth();
    const checkAuth = () => {
      const token = authService.getToken();
      if (token) {
        router.replace('/dashboard');
      } else {
        setIsChecking(false);
      }
    };
    checkAuth();
  }, [router, initializeAuth]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsLoading(true);

    try {
      const { token } = await authService.login(formData.username, formData.password);
      setAuthenticated(true);
      // Fetch user info from API to ensure we have complete user data
      const userInfo = await authService.getCurrentUser();
      if (userInfo) {
        setUser(userInfo);
      } else {
        // Fallback to username from form if API call fails
        setUser({ username: formData.username, email: '' });
      }
      toast.success('Login successful!');
      router.push('/dashboard');
    } catch (error: any) {
      toast.error(error.message || 'Login failed');
    } finally {
      setIsLoading(false);
    }
  };

  if (isChecking) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-primary-50 via-white to-secondary-50">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600"></div>
      </div>
    );
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-primary-50 via-white to-secondary-50 p-4">
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        className="w-full max-w-md"
      >
        <div className="bg-white rounded-2xl shadow-2xl p-8 border border-gray-100">
          {/* Logo/Header */}
          <div className="text-center mb-8">
            <div className="inline-flex items-center justify-center w-16 h-16 bg-gradient-to-br from-primary-500 to-secondary-500 rounded-2xl mb-4">
              <Sparkles className="w-8 h-8 text-white" />
            </div>
            <h1 className="text-3xl font-bold text-gray-900 mb-2">D-MRSCE</h1>
            <p className="text-gray-600">Deep Multimodal Retrieval & Q&A</p>
          </div>

          <form onSubmit={handleSubmit} className="space-y-6">
            <Input
              label="Username"
              type="text"
              placeholder="Enter your username"
              value={formData.username}
              onChange={(e) => setFormData({ ...formData, username: e.target.value })}
              required
            />

            <Input
              label="Password"
              type="password"
              placeholder="Enter your password"
              value={formData.password}
              onChange={(e) => setFormData({ ...formData, password: e.target.value })}
              required
            />

            <Button
              type="submit"
              variant="primary"
              size="lg"
              isLoading={isLoading}
              className="w-full"
            >
              Sign In
            </Button>
          </form>

          <div className="mt-6 text-center">
            <p className="text-gray-600">
              Don't have an account?{' '}
              <Link href="/auth/signup" className="text-primary-600 hover:text-primary-700 font-medium">
                Sign up
              </Link>
            </p>
          </div>
        </div>

        {/* Features Preview */}
        <div className="mt-8 grid grid-cols-3 gap-4 text-center">
          <div className="bg-white/80 backdrop-blur-sm rounded-lg p-4 border border-gray-200">
            <BookOpen className="w-6 h-6 text-primary-600 mx-auto mb-2" />
            <p className="text-sm text-gray-700 font-medium">PDF Q&A</p>
          </div>
          <div className="bg-white/80 backdrop-blur-sm rounded-lg p-4 border border-gray-200">
            <Sparkles className="w-6 h-6 text-secondary-600 mx-auto mb-2" />
            <p className="text-sm text-gray-700 font-medium">Video AI</p>
          </div>
          <div className="bg-white/80 backdrop-blur-sm rounded-lg p-4 border border-gray-200">
            <BookOpen className="w-6 h-6 text-accent-600 mx-auto mb-2" />
            <p className="text-sm text-gray-700 font-medium">Smart Chat</p>
          </div>
        </div>
      </motion.div>
    </div>
  );
}

