'use client';

import React, { useState } from 'react';
import {
  HelpCircle,
  Search,
  BookOpen,
  Keyboard,
  MessageSquare,
  CheckCircle2,
  Send,
} from 'lucide-react';
import { HELP_GUIDES } from '@/lib/saasData';
import { Card } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';
import { Button } from '@/components/ui/Button';
import { Badge } from '@/components/ui/Badge';
import { DemoBanner } from '@/components/ui/DemoBanner';
import toast from 'react-hot-toast';

export default function HelpPage() {
  const [query, setQuery] = useState('');
  const [ticketSubject, setTicketSubject] = useState('');
  const [ticketMessage, setTicketMessage] = useState('');

  const filteredGuides = HELP_GUIDES.filter(
    (g) =>
      g.title.toLowerCase().includes(query.toLowerCase()) ||
      g.summary.toLowerCase().includes(query.toLowerCase()) ||
      g.steps.some((s) => s.toLowerCase().includes(query.toLowerCase()))
  );

  const handlePreviewTicket = (e: React.FormEvent) => {
    e.preventDefault();
    if (!ticketSubject.trim() || !ticketMessage.trim()) {
      toast.error('Please fill in both subject and description');
      return;
    }
    toast.success('Demo support preview submitted (UI only — no external ticket sent)');
    setTicketSubject('');
    setTicketMessage('');
  };

  return (
    <div className="space-y-6 max-w-5xl mx-auto">
      <div>
        <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 tracking-tight flex items-center gap-2.5">
          <HelpCircle className="w-7 h-7 text-indigo-600" />
          Help &amp; Support Center
        </h1>
        <p className="text-sm text-slate-500 mt-1">
          Guides for D-MRSCE modules, keyboard shortcuts, and troubleshooting tips
        </p>
      </div>

      {/* Search Guides */}
      <Card className="p-5">
        <Input
          placeholder="Search help guides (e.g., PDF, Whisper, Flashcards, Code Review)..."
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          leftIcon={<Search className="w-4 h-4" />}
        />
      </Card>

      {/* Module Guides */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
        {filteredGuides.map((guide) => (
          <Card key={guide.id} className="space-y-4">
            <div className="flex items-start gap-3">
              <div className="w-9 h-9 rounded-xl bg-indigo-50 text-indigo-600 flex items-center justify-center flex-shrink-0">
                <BookOpen className="w-4 h-4" />
              </div>
              <div>
                <h2 className="text-base font-bold text-slate-900">{guide.title}</h2>
                <p className="text-xs text-slate-500 mt-0.5 leading-relaxed">{guide.summary}</p>
              </div>
            </div>
            <ol className="space-y-2 pt-2 border-t border-slate-100">
              {guide.steps.map((step, i) => (
                <li key={i} className="flex items-start gap-2.5 text-xs text-slate-700">
                  <span className="w-5 h-5 rounded-full bg-indigo-50 text-indigo-700 font-bold flex items-center justify-center flex-shrink-0 text-[10px]">
                    {i + 1}
                  </span>
                  <span className="leading-relaxed">{step}</span>
                </li>
              ))}
            </ol>
          </Card>
        ))}
      </div>

      {/* Shortcuts & Quick Tips */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <Card className="space-y-4">
          <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
            <Keyboard className="w-4 h-4 text-indigo-600" />
            Keyboard Shortcuts
          </h2>
          <div className="space-y-2.5 text-xs">
            {[
              { keys: 'Ctrl + K', desc: 'Open Quick Jump palette from anywhere in dashboard' },
              { keys: 'Enter', desc: 'Send chat prompt in AI Chat Workspace' },
              { keys: 'Shift + Enter', desc: 'Insert a newline inside chat input' },
              { keys: 'Esc', desc: 'Close active modals and popovers' },
            ].map((s) => (
              <div
                key={s.keys}
                className="flex items-center justify-between gap-3 p-2.5 rounded-xl bg-slate-50 border border-slate-200/70"
              >
                <span className="text-slate-700">{s.desc}</span>
                <kbd className="px-2 py-1 rounded-lg bg-white border border-slate-200 font-mono font-bold text-slate-700 flex-shrink-0">
                  {s.keys}
                </kbd>
              </div>
            ))}
          </div>
        </Card>

        <Card className="space-y-4">
          <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
            <CheckCircle2 className="w-4 h-4 text-teal-600" />
            Troubleshooting Checklist
          </h2>
          <ul className="space-y-2.5 text-xs text-slate-600 leading-relaxed">
            <li className="p-2.5 rounded-xl bg-slate-50 border border-slate-200/70">
              <strong className="text-slate-800">PDF Upload Limits:</strong> Ensure files are valid PDFs under 50MB.
            </li>
            <li className="p-2.5 rounded-xl bg-slate-50 border border-slate-200/70">
              <strong className="text-slate-800">Long Videos:</strong> Summarization &amp; Whisper transcription scale with video length; keep the tab open or let backend finish.
            </li>
            <li className="p-2.5 rounded-xl bg-slate-50 border border-slate-200/70">
              <strong className="text-slate-800">Voice Mic Access:</strong> Grant browser microphone permission when using Voice Recorder.
            </li>
          </ul>
        </Card>
      </div>

      {/* UI-Only Support Form */}
      <Card className="space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
            <MessageSquare className="w-4 h-4 text-indigo-600" />
            Contact Support (UI Preview)
          </h2>
          <Badge variant="default">Demo Form</Badge>
        </div>

        <DemoBanner
          title="UI-Only Support Form"
          message="Submitting this form shows a confirmation toast for demonstration only. No external support backend is connected."
        />

        <form onSubmit={handlePreviewTicket} className="space-y-4">
          <Input
            label="Subject"
            placeholder="Briefly describe your question or feedback..."
            value={ticketSubject}
            onChange={(e) => setTicketSubject(e.target.value)}
          />
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1.5">Details</label>
            <textarea
              rows={3}
              value={ticketMessage}
              onChange={(e) => setTicketMessage(e.target.value)}
              placeholder="Include steps or module details..."
              className="w-full px-4 py-2.5 border border-slate-200 rounded-xl text-sm text-slate-900 focus:outline-none focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-500"
            />
          </div>
          <div className="flex justify-end">
            <Button type="submit" variant="primary" size="sm">
              <Send className="w-4 h-4" />
              Submit Preview
            </Button>
          </div>
        </form>
      </Card>
    </div>
  );
}
