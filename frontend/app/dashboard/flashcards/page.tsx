'use client';

import React, { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { BookOpen, RotateCcw, Check, X, Loader2, Sparkles, ChevronLeft, ChevronRight, Layers } from 'lucide-react';
import { studyAPI, pdfAPI, youtubeAPI } from '@/services/api';
import { useApp } from '@/contexts/AppContext';
import toast from 'react-hot-toast';

const MotionDiv = motion.div as any;

interface Flashcard {
  id: number;
  front: string;
  back: string;
  box_level: number;
  times_reviewed: number;
  times_correct: number;
  source_type: string;
  source_id: number;
}

interface Source {
  id: number;
  name: string;
  type: 'pdf' | 'youtube';
}

export default function FlashcardsPage() {
  const { isAuthenticated } = useApp();
  const [cards, setCards] = useState<Flashcard[]>([]);
  const [sources, setSources] = useState<Source[]>([]);
  const [selectedSource, setSelectedSource] = useState<Source | null>(null);
  const [currentIndex, setCurrentIndex] = useState(0);
  const [isFlipped, setIsFlipped] = useState(false);
  const [loading, setLoading] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [mode, setMode] = useState<'browse' | 'review'>('browse');

  useEffect(() => {
    if (isAuthenticated) {
      loadSources();
      loadCards();
    }
  }, [isAuthenticated]);

  const loadSources = async () => {
    try {
      const [pdfRes, ytRes] = await Promise.all([
        pdfAPI.list().catch(() => ({ data: [] })),
        youtubeAPI.list().catch(() => ({ data: [] }))
      ]);
      const pdfSources = (Array.isArray(pdfRes.data) ? pdfRes.data : pdfRes.data?.documents || [])
        .map((p: any) => ({ id: p.id, name: p.filename || p.title || `PDF ${p.id}`, type: 'pdf' as const }));
      const ytSources = (Array.isArray(ytRes.data) ? ytRes.data : ytRes.data?.videos || [])
        .map((v: any) => ({ id: v.id, name: v.title || `Video ${v.video_id}`, type: 'youtube' as const }));
      setSources([...pdfSources, ...ytSources]);
    } catch { /* ignore */ }
  };

  const loadCards = async () => {
    setLoading(true);
    try {
      const res = await studyAPI.getFlashcards();
      setCards(res.data || []);
    } catch { setCards([]); }
    finally { setLoading(false); }
  };

  const handleGenerate = async () => {
    if (!selectedSource) { toast.error('Select a source first'); return; }
    setGenerating(true);
    try {
      const res = await studyAPI.generateFlashcards(selectedSource.type, selectedSource.id, 10);
      toast.success(`Generated ${res.data.count} flashcards!`);
      await loadCards();
      setCurrentIndex(0);
    } catch (err: any) {
      toast.error(err.response?.data?.detail || 'Failed to generate');
    } finally { setGenerating(false); }
  };

  const handleReview = async (correct: boolean) => {
    const card = cards[currentIndex];
    if (!card) return;
    try {
      await studyAPI.reviewFlashcard(card.id, correct);
      toast.success(correct ? 'Correct! 🎉' : 'Keep studying! 💪');
      setIsFlipped(false);
      if (currentIndex < cards.length - 1) {
        setTimeout(() => setCurrentIndex(prev => prev + 1), 300);
      } else {
        toast.success('All cards reviewed!');
        await loadCards();
        setCurrentIndex(0);
      }
    } catch { toast.error('Review failed'); }
  };

  const boxColors = ['bg-red-500', 'bg-orange-500', 'bg-yellow-500', 'bg-blue-500', 'bg-emerald-500'];
  const currentCard = cards[currentIndex];

  if (!isAuthenticated) {
    return (
      <div className="flex items-center justify-center h-full">
        <p className="text-slate-500">Please log in to access flashcards.</p>
      </div>
    );
  }

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 tracking-tight flex items-center gap-3">
            <div className="w-10 h-10 bg-gradient-to-br from-indigo-600 to-violet-600 rounded-xl flex items-center justify-center shadow-md shadow-indigo-200">
              <BookOpen className="w-5 h-5 text-white" />
            </div>
            Flashcard Studio
          </h1>
          <p className="text-sm text-slate-500 mt-1">
            {cards.length} cards · Leitner 5-Box Spaced Repetition
          </p>
        </div>
      </div>

      {/* Generate Section */}
      <div className="bg-white border border-slate-200/80 rounded-2xl p-6 shadow-sm">
        <h3 className="text-sm font-bold text-slate-800 mb-3 flex items-center gap-2">
          <Sparkles className="w-4 h-4 text-indigo-600" /> Generate New Flashcards
        </h3>
        <div className="flex flex-col sm:flex-row gap-3">
          <select
            value={selectedSource ? `${selectedSource.type}:${selectedSource.id}` : ''}
            onChange={(e) => {
              if (!e.target.value) { setSelectedSource(null); return; }
              const [type, id] = e.target.value.split(':');
              const src = sources.find(s => s.type === type && s.id === Number(id));
              setSelectedSource(src || null);
            }}
            className="flex-1 px-4 py-2.5 border border-slate-200 rounded-xl text-sm bg-white focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-500 outline-none"
          >
            <option value="">Select a document or video...</option>
            {sources.map(s => (
              <option key={`${s.type}:${s.id}`} value={`${s.type}:${s.id}`}>
                {s.type === 'pdf' ? '📄' : '🎬'} {s.name}
              </option>
            ))}
          </select>
          <button
            onClick={handleGenerate}
            disabled={generating || !selectedSource}
            className="px-6 py-2.5 bg-gradient-to-r from-indigo-600 to-violet-600 text-white rounded-xl text-sm font-semibold hover:shadow-md transition-all disabled:opacity-50 flex items-center justify-center gap-2"
          >
            {generating ? <Loader2 className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4" />}
            {generating ? 'Generating...' : 'Generate Deck'}
          </button>
        </div>
      </div>

      {/* Box Distribution */}
      {cards.length > 0 && (
        <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm">
          <h3 className="text-sm font-semibold text-slate-700 mb-4 flex items-center gap-2">
            <Layers className="w-4 h-4 text-violet-500" /> Leitner Box Distribution
          </h3>
          <div className="flex gap-2">
            {[1, 2, 3, 4, 5].map(level => {
              const count = cards.filter(c => c.box_level === level).length;
              const pct = cards.length > 0 ? (count / cards.length) * 100 : 0;
              return (
                <div key={level} className="flex-1 text-center">
                  <div className="h-20 bg-slate-100 rounded-lg relative overflow-hidden mb-2">
                    <MotionDiv
                      className={`absolute bottom-0 left-0 right-0 ${boxColors[level - 1]} rounded-lg`}
                      initial={{ height: 0 }}
                      animate={{ height: `${pct}%` }}
                      transition={{ duration: 0.6, delay: level * 0.1 }}
                    />
                  </div>
                  <p className="text-xs font-bold text-slate-700">Box {level}</p>
                  <p className="text-xs text-slate-500">{count}</p>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Card Display */}
      {loading ? (
        <div className="flex justify-center py-20">
          <Loader2 className="w-8 h-8 animate-spin text-violet-500" />
        </div>
      ) : cards.length === 0 ? (
        <div className="text-center py-20 bg-white border border-slate-200 rounded-2xl">
          <BookOpen className="w-16 h-16 text-slate-300 mx-auto mb-4" />
          <p className="text-slate-500 text-lg">No flashcards yet</p>
          <p className="text-slate-400 text-sm">Select a source and generate flashcards to get started!</p>
        </div>
      ) : (
        <div className="space-y-6">
          {/* Navigation */}
          <div className="flex items-center justify-between">
            <button
              onClick={() => { setIsFlipped(false); setCurrentIndex(Math.max(0, currentIndex - 1)); }}
              disabled={currentIndex === 0}
              className="p-2 hover:bg-slate-100 rounded-xl disabled:opacity-30 transition-colors"
            >
              <ChevronLeft className="w-6 h-6 text-slate-600" />
            </button>
            <span className="text-sm font-medium text-slate-500">
              {currentIndex + 1} / {cards.length}
            </span>
            <button
              onClick={() => { setIsFlipped(false); setCurrentIndex(Math.min(cards.length - 1, currentIndex + 1)); }}
              disabled={currentIndex === cards.length - 1}
              className="p-2 hover:bg-slate-100 rounded-xl disabled:opacity-30 transition-colors"
            >
              <ChevronRight className="w-6 h-6 text-slate-600" />
            </button>
          </div>

          {/* 3D Flip Card */}
          {currentCard && (
            <div
              className="perspective-1000 cursor-pointer"
              onClick={() => setIsFlipped(!isFlipped)}
              style={{ perspective: '1000px' }}
            >
              <MotionDiv
                className="relative w-full h-72"
                animate={{ rotateY: isFlipped ? 180 : 0 }}
                transition={{ duration: 0.6, type: 'spring', stiffness: 100 }}
                style={{ transformStyle: 'preserve-3d' }}
              >
                {/* Front */}
                <div
                  className="absolute inset-0 bg-gradient-to-br from-violet-50 to-purple-50 border-2 border-violet-200 rounded-2xl p-8 flex flex-col items-center justify-center shadow-lg"
                  style={{ backfaceVisibility: 'hidden' }}
                >
                  <p className="text-xs font-semibold text-violet-500 uppercase tracking-wider mb-4">Question</p>
                  <p className="text-xl font-semibold text-slate-800 text-center leading-relaxed">{currentCard.front}</p>
                  <p className="text-xs text-slate-400 mt-6">Click to flip</p>
                </div>
                {/* Back */}
                <div
                  className="absolute inset-0 bg-gradient-to-br from-emerald-50 to-teal-50 border-2 border-emerald-200 rounded-2xl p-8 flex flex-col items-center justify-center shadow-lg"
                  style={{ backfaceVisibility: 'hidden', transform: 'rotateY(180deg)' }}
                >
                  <p className="text-xs font-semibold text-emerald-500 uppercase tracking-wider mb-4">Answer</p>
                  <p className="text-xl font-semibold text-slate-800 text-center leading-relaxed">{currentCard.back}</p>
                  <div className="flex items-center gap-1 mt-4">
                    <div className={`w-2 h-2 rounded-full ${boxColors[currentCard.box_level - 1]}`} />
                    <span className="text-xs text-slate-400">Box {currentCard.box_level}</span>
                  </div>
                </div>
              </MotionDiv>
            </div>
          )}

          {/* Review Buttons */}
          {isFlipped && currentCard && (
            <MotionDiv
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              className="flex items-center justify-center gap-4"
            >
              <button
                onClick={() => handleReview(false)}
                className="flex items-center gap-2 px-6 py-3 bg-red-50 hover:bg-red-100 text-red-600 rounded-xl font-medium transition-colors border border-red-200"
              >
                <X className="w-5 h-5" /> Missed it
              </button>
              <button
                onClick={() => handleReview(true)}
                className="flex items-center gap-2 px-6 py-3 bg-emerald-50 hover:bg-emerald-100 text-emerald-600 rounded-xl font-medium transition-colors border border-emerald-200"
              >
                <Check className="w-5 h-5" /> Got it!
              </button>
            </MotionDiv>
          )}
        </div>
      )}
    </div>
  );
}
