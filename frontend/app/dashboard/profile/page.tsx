'use client';

import React, { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import {
  User as UserIcon,
  Mail,
  Shield,
  Crown,
  FileText,
  Video,
  LogOut,
  Save,
  KeyRound,
} from 'lucide-react';
import { useApp } from '@/contexts/AppContext';
import { useSaaS } from '@/contexts/SaaSContext';
import { authService } from '@/services/auth';
import { studyAPI } from '@/services/api';
import { Card } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import { Input } from '@/components/ui/Input';
import { Button } from '@/components/ui/Button';
import toast from 'react-hot-toast';

export default function ProfilePage() {
  const router = useRouter();
  const { user, pdfHistory, videoHistory, setAuthenticated, setUser } = useApp();
  const { currentPlan, preferences, updatePreferences } = useSaaS();

  const [institutionTag, setInstitutionTag] = useState(preferences.institutionTag);
  const [bio, setBio] = useState(preferences.bio);
  const [studyStats, setStudyStats] = useState<any>(null);

  useEffect(() => {
    setInstitutionTag(preferences.institutionTag);
    setBio(preferences.bio);
  }, [preferences.institutionTag, preferences.bio]);

  useEffect(() => {
    studyAPI
      .getStudyAnalytics()
      .then((res: any) => setStudyStats(res.data))
      .catch(() => setStudyStats(null));
  }, []);

  const handleSaveLocalProfile = (e: React.FormEvent) => {
    e.preventDefault();
    updatePreferences({ institutionTag, bio });
    toast.success('Local profile preferences saved');
  };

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

  return (
    <div className="space-y-6 max-w-4xl mx-auto">
      <div>
        <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 tracking-tight">
          Account Profile
        </h1>
        <p className="text-sm text-slate-500 mt-1">
          Authenticated account identity and workspace summary
        </p>
      </div>

      {/* Identity Card */}
      <Card>
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-6">
          <div className="flex items-center gap-4">
            <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-indigo-600 to-violet-600 text-white font-extrabold text-2xl flex items-center justify-center shadow-lg shadow-indigo-200 flex-shrink-0">
              {user?.username?.[0]?.toUpperCase() || 'U'}
            </div>
            <div>
              <div className="flex flex-wrap items-center gap-2">
                <h2 className="text-xl font-bold text-slate-900">{user?.username || 'User'}</h2>
                <Badge variant={user?.is_admin ? 'rose' : 'indigo'}>
                  <Shield className="w-3 h-3" />
                  {user?.is_admin ? 'Administrator' : 'Researcher'}
                </Badge>
                <Badge variant="teal">
                  <Crown className="w-3 h-3" />
                  {currentPlan.name} (Preview)
                </Badge>
              </div>
              <p className="text-sm text-slate-500 flex items-center gap-1.5 mt-1">
                <Mail className="w-3.5 h-3.5 text-slate-400" />
                {user?.email || 'No email returned by session'}
              </p>
              {user?.id !== undefined && (
                <p className="text-xs text-slate-400 mt-0.5 font-mono">Account ID: #{user.id}</p>
              )}
            </div>
          </div>

          <Button variant="danger" size="sm" onClick={handleLogout}>
            <LogOut className="w-4 h-4" />
            Sign Out
          </Button>
        </div>
      </Card>

      {/* Real Activity Stats */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
        <Card className="p-4 text-center">
          <FileText className="w-5 h-5 text-teal-600 mx-auto mb-1.5" />
          <p className="text-2xl font-extrabold text-slate-900">{pdfHistory.length}</p>
          <p className="text-xs text-slate-500">PDFs</p>
        </Card>
        <Card className="p-4 text-center">
          <Video className="w-5 h-5 text-rose-500 mx-auto mb-1.5" />
          <p className="text-2xl font-extrabold text-slate-900">{videoHistory.length}</p>
          <p className="text-xs text-slate-500">Videos</p>
        </Card>
        <Card className="p-4 text-center">
          <UserIcon className="w-5 h-5 text-indigo-600 mx-auto mb-1.5" />
          <p className="text-2xl font-extrabold text-slate-900">
            {studyStats?.flashcards?.total_cards ?? 0}
          </p>
          <p className="text-xs text-slate-500">Flashcards</p>
        </Card>
        <Card className="p-4 text-center">
          <KeyRound className="w-5 h-5 text-amber-600 mx-auto mb-1.5" />
          <p className="text-2xl font-extrabold text-slate-900">
            {studyStats?.quizzes?.total_quizzes ?? 0}
          </p>
          <p className="text-xs text-slate-500">Quizzes</p>
        </Card>
      </div>

      {/* Local UI Display Metadata */}
      <Card>
        <div className="flex items-center justify-between mb-4">
          <div>
            <h2 className="text-base font-bold text-slate-900">Workspace Display Notes</h2>
            <p className="text-xs text-slate-500">
              Stored locally in your browser UI preferences (backend account fields are read-only)
            </p>
          </div>
          <Badge variant="default">Local UI Preference</Badge>
        </div>

        <form onSubmit={handleSaveLocalProfile} className="space-y-4">
          <Input
            label="Workspace / Institution Label"
            value={institutionTag}
            onChange={(e) => setInstitutionTag(e.target.value)}
            placeholder="e.g., AI Research Lab"
          />
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1.5">
              Research Focus Bio
            </label>
            <textarea
              rows={3}
              value={bio}
              onChange={(e) => setBio(e.target.value)}
              className="w-full px-4 py-2.5 border border-slate-200 rounded-xl text-sm text-slate-900 focus:outline-none focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-500"
            />
          </div>
          <div className="flex justify-end">
            <Button type="submit" variant="primary" size="sm">
              <Save className="w-4 h-4" />
              Save Local Preferences
            </Button>
          </div>
        </form>
      </Card>
    </div>
  );
}
