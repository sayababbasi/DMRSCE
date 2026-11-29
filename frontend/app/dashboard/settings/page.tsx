'use client';

import React, { useEffect, useState } from 'react';
import {
  Settings,
  Bell,
  ShieldCheck,
  Sliders,
  CheckCircle2,
  RefreshCw,
} from 'lucide-react';
import { useSaaS } from '@/contexts/SaaSContext';
import { healthCheck } from '@/services/api';
import { Card } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import toast from 'react-hot-toast';

export default function SettingsPage() {
  const { preferences, updatePreferences, addNotification } = useSaaS();
  const [backendStatus, setBackendStatus] = useState<'checking' | 'online' | 'offline'>('checking');

  const checkHealth = () => {
    setBackendStatus('checking');
    healthCheck()
      .then(() => setBackendStatus('online'))
      .catch(() => setBackendStatus('offline'));
  };

  useEffect(() => {
    checkHealth();
  }, []);

  const ToggleRow = ({
    label,
    description,
    checked,
    onChange,
    badge,
  }: {
    label: string;
    description: string;
    checked: boolean;
    onChange: (val: boolean) => void;
    badge?: string;
  }) => (
    <div className="flex items-start justify-between gap-4 py-4 border-b border-slate-100 last:border-b-0">
      <div>
        <div className="flex items-center gap-2">
          <p className="text-sm font-semibold text-slate-900">{label}</p>
          {badge && <Badge variant="default">{badge}</Badge>}
        </div>
        <p className="text-xs text-slate-500 mt-0.5 leading-relaxed">{description}</p>
      </div>
      <button
        type="button"
        role="switch"
        aria-checked={checked}
        onClick={() => {
          onChange(!checked);
          toast.success(`${label} ${!checked ? 'enabled' : 'disabled'}`);
        }}
        className={`relative inline-flex h-6 w-11 flex-shrink-0 cursor-pointer rounded-full border-2 border-transparent transition-colors duration-200 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:ring-offset-2 ${
          checked ? 'bg-indigo-600' : 'bg-slate-200'
        }`}
      >
        <span
          className={`pointer-events-none inline-block h-5 w-5 transform rounded-full bg-white shadow transition duration-200 ${
            checked ? 'translate-x-5' : 'translate-x-0'
          }`}
        />
      </button>
    </div>
  );

  return (
    <div className="space-y-6 max-w-4xl mx-auto">
      <div>
        <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 tracking-tight flex items-center gap-2.5">
          <Settings className="w-7 h-7 text-indigo-600" />
          Workspace Settings
        </h1>
        <p className="text-sm text-slate-500 mt-1">
          Configure local UI behavior, notification preferences, and inspect AI backend status
        </p>
      </div>

      {/* Workspace Behavior */}
      <Card>
        <div className="flex items-center justify-between mb-2">
          <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
            <Sliders className="w-4 h-4 text-indigo-600" />
            Interface &amp; Chat Preferences
          </h2>
          <Badge variant="indigo">Saved Locally</Badge>
        </div>
        <div className="mt-2">
          <ToggleRow
            label="Auto-scroll Chat Messages"
            description="Automatically scroll to the newest AI response or retrieved citation."
            checked={preferences.autoScrollChat}
            onChange={(v) => updatePreferences({ autoScrollChat: v })}
          />
          <ToggleRow
            label="Show Source Snippets by Default"
            description="Display citation controls prominently beneath RAG responses."
            checked={preferences.showSourceSnippets}
            onChange={(v) => updatePreferences({ showSourceSnippets: v })}
          />
          <ToggleRow
            label="Automatic Voice Language Detection"
            description="Detect English, Urdu, or Hindi automatically during TTS voice synthesis."
            checked={preferences.voiceAutoDetect}
            onChange={(v) => updatePreferences({ voiceAutoDetect: v })}
          />
          <ToggleRow
            label="Compact Workspace Density"
            description="Reduce spacing slightly in dense library tables and lists."
            checked={preferences.compactMode}
            onChange={(v) => updatePreferences({ compactMode: v })}
          />
        </div>
      </Card>

      {/* Notification Preferences */}
      <Card>
        <div className="flex items-center justify-between mb-2">
          <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
            <Bell className="w-4 h-4 text-rose-500" />
            Notification Preferences
          </h2>
          <Badge variant="default">UI Preview</Badge>
        </div>
        <div className="mt-2">
          <ToggleRow
            label="Weekly Study Digest (Preview)"
            description="UI preference preview for flashcard and quiz review reminders."
            checked={preferences.emailDigestPreview}
            onChange={(v) => updatePreferences({ emailDigestPreview: v })}
            badge="Demo Toggle"
          />
          <ToggleRow
            label="Product & Model Release Notes (Preview)"
            description="UI preference preview for local model and feature announcements."
            checked={preferences.productUpdatesPreview}
            onChange={(v) => updatePreferences({ productUpdatesPreview: v })}
            badge="Demo Toggle"
          />
        </div>
        <div className="mt-4 pt-4 border-t border-slate-100 flex justify-end">
          <Button
            variant="outline"
            size="sm"
            onClick={() => {
              addNotification({
                title: 'Test Notification',
                description: 'In-app notification center is working properly.',
                type: 'success',
              });
              toast.success('Test notification added to top bar bell');
            }}
          >
            Send Test Notification
          </Button>
        </div>
      </Card>

      {/* Local Privacy & Backend Connectivity */}
      <Card>
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div className="flex items-start gap-3">
            <div className="w-10 h-10 rounded-xl bg-teal-50 text-teal-600 flex items-center justify-center flex-shrink-0">
              <ShieldCheck className="w-5 h-5" />
            </div>
            <div>
              <h2 className="text-base font-bold text-slate-900">
                Local AI &amp; Privacy Architecture
              </h2>
              <p className="text-xs text-slate-500 mt-1 leading-relaxed max-w-xl">
                D-MRSCE connects directly to your configured local FastAPI backend for PDF chunking, Whisper transcription, Qdrant vector search, and LLM generation.
              </p>
              <div className="mt-3 flex items-center gap-2">
                {backendStatus === 'online' ? (
                  <Badge variant="emerald" dot>
                    <CheckCircle2 className="w-3 h-3" /> Backend Health Check Passed
                  </Badge>
                ) : backendStatus === 'offline' ? (
                  <Badge variant="amber" dot>
                    Backend Unreachable (Check FastAPI server)
                  </Badge>
                ) : (
                  <Badge variant="default">Checking backend...</Badge>
                )}
              </div>
            </div>
          </div>
          <Button variant="outline" size="sm" onClick={checkHealth}>
            <RefreshCw className={`w-3.5 h-3.5 ${backendStatus === 'checking' ? 'animate-spin' : ''}`} />
            Verify Health
          </Button>
        </div>
      </Card>
    </div>
  );
}
