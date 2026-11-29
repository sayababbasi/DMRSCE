'use client';

import React, { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { BrainCircuit, Loader2, Sparkles, CheckCircle2, XCircle, Trophy, RotateCcw } from 'lucide-react';
import { studyAPI, pdfAPI, youtubeAPI } from '@/services/api';
import { useApp } from '@/contexts/AppContext';
import toast from 'react-hot-toast';

const MotionDiv = motion.div as any;

interface Question {
  id: number;
  question: string;
  options: string[];
  difficulty_level: string;
  correct_index?: number;
  explanation?: string;
  user_answer?: number;
  is_correct?: boolean;
}

interface Source {
  id: number;
  name: string;
  type: 'pdf' | 'youtube';
}

export default function QuizPage() {
  const { isAuthenticated } = useApp();
  const [sources, setSources] = useState<Source[]>([]);
  const [selectedSource, setSelectedSource] = useState<Source | null>(null);
  const [difficulty, setDifficulty] = useState('medium');
  const [questionCount, setQuestionCount] = useState(5);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [questions, setQuestions] = useState<Question[]>([]);
  const [currentQ, setCurrentQ] = useState(0);
  const [selectedAnswer, setSelectedAnswer] = useState<number | null>(null);
  const [score, setScore] = useState(0);
  const [loading, setLoading] = useState(false);
  const [completed, setCompleted] = useState(false);
  const [results, setResults] = useState<any>(null);

  useEffect(() => {
    if (isAuthenticated) loadSources();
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

  const startQuiz = async () => {
    if (!selectedSource) { toast.error('Select a source first'); return; }
    setLoading(true);
    try {
      const res = await studyAPI.startQuiz(selectedSource.type, selectedSource.id, difficulty, questionCount);
      setSessionId(res.data.session_id);
      setQuestions(res.data.questions);
      setCurrentQ(0);
      setScore(0);
      setCompleted(false);
      setResults(null);
      setSelectedAnswer(null);
      toast.success('Quiz started!');
    } catch (err: any) {
      toast.error(err.response?.data?.detail || 'Failed to start quiz');
    } finally { setLoading(false); }
  };

  const submitAnswer = async () => {
    if (selectedAnswer === null || !sessionId) return;
    const q = questions[currentQ];
    try {
      const res = await studyAPI.answerQuestion(sessionId, q.id, selectedAnswer);
      const updated = [...questions];
      updated[currentQ] = {
        ...updated[currentQ],
        correct_index: res.data.correct_index,
        explanation: res.data.explanation,
        user_answer: selectedAnswer,
        is_correct: res.data.is_correct
      };
      setQuestions(updated);
      setScore(res.data.score);

      if (res.data.completed) {
        setCompleted(true);
        // Fire confetti
        try {
          const confetti = (await import('canvas-confetti')).default;
          confetti({ particleCount: 150, spread: 80, origin: { y: 0.6 } });
        } catch {}
      }
    } catch { toast.error('Failed to submit answer'); }
  };

  const nextQuestion = () => {
    if (currentQ < questions.length - 1) {
      setCurrentQ(prev => prev + 1);
    }
  };

  const prevQuestion = () => {
    if (currentQ > 0) {
      setCurrentQ(prev => prev - 1);
    }
  };

  useEffect(() => {
    const q = questions[currentQ];
    if (q?.user_answer !== undefined) {
      setSelectedAnswer(q.user_answer);
    } else {
      setSelectedAnswer(null);
    }
  }, [currentQ, questions]);

  const viewResults = async () => {
    if (!sessionId) return;
    try {
      const res = await studyAPI.getQuizResults(sessionId);
      setResults(res.data);
    } catch { toast.error('Failed to load results'); }
  };

  const resetQuiz = () => {
    setSessionId(null);
    setQuestions([]);
    setCurrentQ(0);
    setScore(0);
    setCompleted(false);
    setResults(null);
    setSelectedAnswer(null);
  };

  const difficultyColors: Record<string, string> = {
    easy: 'bg-emerald-100 text-emerald-700 border-emerald-200',
    medium: 'bg-amber-100 text-amber-700 border-amber-200',
    hard: 'bg-red-100 text-red-700 border-red-200',
    adaptive: 'bg-violet-100 text-violet-700 border-violet-200'
  };

  const optionLetters = ['A', 'B', 'C', 'D'];

  if (!isAuthenticated) {
    return (
      <div className="flex items-center justify-center h-full">
        <p className="text-slate-500">Please log in to access quizzes.</p>
      </div>
    );
  }

  // Results View
  if (results) {
    return (
      <div className="max-w-3xl mx-auto px-4 py-8 space-y-8">
        <div className="text-center">
          <Trophy className="w-16 h-16 text-amber-500 mx-auto mb-4" />
          <h1 className="text-3xl font-bold text-slate-900 mb-2">Quiz Complete!</h1>
          <p className="text-5xl font-extrabold text-transparent bg-clip-text bg-gradient-to-r from-violet-600 to-purple-600 mb-2">{Math.round(results.score)}%</p>
          <p className="text-slate-500">{results.correct_answers} / {results.total_questions} correct</p>
        </div>
        <div className="space-y-4">
          {results.questions.map((q: any, i: number) => (
            <div key={q.id} className={`p-5 rounded-2xl border ${q.is_correct ? 'bg-emerald-50 border-emerald-200' : 'bg-red-50 border-red-200'}`}>
              <p className="font-semibold text-slate-800 mb-3">Q{i + 1}: {q.question}</p>
              <div className="grid grid-cols-2 gap-2 mb-3">
                {q.options.map((opt: string, j: number) => (
                  <div key={j} className={`px-3 py-2 rounded-lg text-sm ${j === q.correct_index ? 'bg-emerald-200 text-emerald-800 font-semibold' : j === q.user_answer && !q.is_correct ? 'bg-red-200 text-red-800' : 'bg-white text-slate-600'}`}>
                    {optionLetters[j]}. {opt}
                  </div>
                ))}
              </div>
              {q.explanation && <p className="text-xs text-slate-500 italic">{q.explanation}</p>}
            </div>
          ))}
        </div>
        <div className="text-center">
          <button onClick={resetQuiz} className="px-6 py-3 bg-gradient-to-r from-violet-600 to-purple-600 text-white rounded-xl font-medium hover:shadow-lg transition-all flex items-center gap-2 mx-auto">
            <RotateCcw className="w-4 h-4" /> Take Another Quiz
          </button>
        </div>
      </div>
    );
  }

  // Setup View (no active quiz)
  if (!sessionId) {
    return (
      <div className="max-w-3xl mx-auto space-y-6">
        <div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 tracking-tight flex items-center gap-3">
            <div className="w-10 h-10 bg-gradient-to-br from-amber-500 to-orange-600 rounded-xl flex items-center justify-center shadow-md shadow-amber-200">
              <BrainCircuit className="w-5 h-5 text-white" />
            </div>
            Adaptive Quiz
          </h1>
          <p className="text-sm text-slate-500 mt-1">
            Test comprehension with difficulty-tuned questions and instant explanations
          </p>
        </div>

        <div className="bg-white border border-slate-200/80 rounded-2xl p-6 sm:p-8 shadow-sm space-y-6">
          {/* Source */}
          <div>
            <label className="text-sm font-bold text-slate-800 mb-2 block">Source Material</label>
            <select
              value={selectedSource ? `${selectedSource.type}:${selectedSource.id}` : ''}
              onChange={(e) => {
                if (!e.target.value) { setSelectedSource(null); return; }
                const [type, id] = e.target.value.split(':');
                setSelectedSource(sources.find(s => s.type === type && s.id === Number(id)) || null);
              }}
              className="w-full px-4 py-2.5 border border-slate-200 rounded-xl text-sm bg-white focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-500 outline-none"
            >
              <option value="">Select a document or video...</option>
              {sources.map(s => (
                <option key={`${s.type}:${s.id}`} value={`${s.type}:${s.id}`}>
                  {s.type === 'pdf' ? '📄' : '🎬'} {s.name}
                </option>
              ))}
            </select>
          </div>

          {/* Difficulty */}
          <div>
            <label className="text-sm font-bold text-slate-800 mb-2 block">Difficulty Mode</label>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5">
              {['easy', 'medium', 'hard', 'adaptive'].map(d => (
                <button
                  key={d}
                  onClick={() => setDifficulty(d)}
                  className={`px-4 py-2.5 rounded-xl text-sm font-semibold border transition-all capitalize ${difficulty === d ? difficultyColors[d] + ' shadow-sm' : 'bg-white text-slate-600 border-slate-200 hover:bg-slate-50'}`}
                >
                  {d === 'adaptive' ? '🧠 Adaptive' : d}
                </button>
              ))}
            </div>
          </div>

          {/* Count */}
          <div>
            <div className="flex items-center justify-between mb-2">
              <label className="text-sm font-bold text-slate-800">Question Count</label>
              <span className="text-xs font-bold text-indigo-600 bg-indigo-50 px-2.5 py-0.5 rounded-full">
                {questionCount} questions
              </span>
            </div>
            <input type="range" min={3} max={10} value={questionCount} onChange={(e) => setQuestionCount(Number(e.target.value))} className="w-full accent-indigo-600" />
          </div>

          <button
            onClick={startQuiz}
            disabled={loading || !selectedSource}
            className="w-full px-6 py-3.5 bg-gradient-to-r from-indigo-600 to-violet-600 hover:from-indigo-700 hover:to-violet-700 text-white rounded-xl text-sm font-bold hover:shadow-lg transition-all disabled:opacity-50 flex items-center justify-center gap-2"
          >
            {loading ? <Loader2 className="w-5 h-5 animate-spin" /> : <Sparkles className="w-5 h-5" />}
            {loading ? 'Generating Questions...' : 'Start Quiz'}
          </button>
        </div>
      </div>
    );
  }

  // Active Quiz View
  const q = questions[currentQ];
  const answered = q?.user_answer !== undefined;

  return (
    <div className="max-w-3xl mx-auto px-4 py-8 space-y-6">
      {/* Progress */}
      <div className="flex items-center justify-between mb-2">
        <span className="text-sm font-medium text-slate-500">Question {currentQ + 1} / {questions.length}</span>
        <span className="text-sm font-bold text-violet-600">{Math.round(score)}% score</span>
      </div>
      <div className="w-full bg-slate-100 rounded-full h-2">
        <MotionDiv
          className="bg-gradient-to-r from-violet-500 to-purple-500 h-2 rounded-full"
          animate={{ width: `${((currentQ + (answered ? 1 : 0)) / questions.length) * 100}%` }}
        />
      </div>

      {/* Question Card */}
      <AnimatePresence mode="wait">
        <MotionDiv
          key={currentQ}
          initial={{ opacity: 0, x: 30 }}
          animate={{ opacity: 1, x: 0 }}
          exit={{ opacity: 0, x: -30 }}
          className="bg-white border border-slate-200 rounded-2xl p-8 shadow-sm"
        >
          <div className={`inline-block px-3 py-1 rounded-full text-xs font-semibold border mb-4 ${difficultyColors[q?.difficulty_level || 'medium']}`}>
            {q?.difficulty_level || 'medium'}
          </div>
          <h2 className="text-xl font-bold text-slate-900 mb-6">{q?.question}</h2>

          <div className="space-y-3">
            {q?.options.map((opt, i) => {
              let cls = 'bg-slate-50 border-slate-200 hover:bg-violet-50 hover:border-violet-300';
              if (answered) {
                if (i === q.correct_index) cls = 'bg-emerald-50 border-emerald-400 ring-2 ring-emerald-200';
                else if (i === selectedAnswer && !q.is_correct) cls = 'bg-red-50 border-red-400 ring-2 ring-red-200';
                else cls = 'bg-slate-50 border-slate-200 opacity-50';
              } else if (selectedAnswer === i) {
                cls = 'bg-violet-50 border-violet-400 ring-2 ring-violet-200';
              }

              return (
                <button
                  key={i}
                  onClick={() => !answered && setSelectedAnswer(i)}
                  disabled={answered}
                  className={`w-full flex items-center gap-4 p-4 rounded-xl border text-left transition-all ${cls}`}
                >
                  <span className="w-8 h-8 rounded-lg bg-white border border-slate-200 flex items-center justify-center text-sm font-bold text-slate-600 flex-shrink-0">
                    {optionLetters[i]}
                  </span>
                  <span className="text-sm text-slate-700 font-medium">{opt}</span>
                  {answered && i === q.correct_index && <CheckCircle2 className="w-5 h-5 text-emerald-500 ml-auto" />}
                  {answered && i === selectedAnswer && !q.is_correct && i !== q.correct_index && <XCircle className="w-5 h-5 text-red-500 ml-auto" />}
                </button>
              );
            })}
          </div>

          {/* Explanation */}
          {answered && q?.explanation && (
            <MotionDiv initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="mt-4 p-4 bg-blue-50 border border-blue-200 rounded-xl">
              <p className="text-sm text-blue-800"><strong>Explanation:</strong> {q.explanation}</p>
            </MotionDiv>
          )}
        </MotionDiv>
      </AnimatePresence>

      {/* Action Buttons */}
      <div className="flex justify-center gap-4 mt-6">
        <button
          onClick={prevQuestion}
          disabled={currentQ === 0}
          className="px-6 py-3 bg-white border border-slate-200 text-slate-700 rounded-xl font-medium hover:bg-slate-50 transition-all disabled:opacity-50"
        >
          ← Previous
        </button>

        {!answered ? (
          <button
            onClick={submitAnswer}
            disabled={selectedAnswer === null}
            className="px-8 py-3 bg-gradient-to-r from-violet-600 to-purple-600 text-white rounded-xl font-medium hover:shadow-lg disabled:opacity-50 transition-all"
          >
            Submit Answer
          </button>
        ) : currentQ === questions.length - 1 ? (
          <button
            onClick={viewResults}
            className="px-8 py-3 bg-gradient-to-r from-amber-500 to-orange-600 text-white rounded-xl font-medium hover:shadow-lg transition-all flex items-center gap-2"
          >
            <Trophy className="w-5 h-5" /> View Results
          </button>
        ) : (
          <button
            onClick={nextQuestion}
            className="px-8 py-3 bg-gradient-to-r from-violet-600 to-purple-600 text-white rounded-xl font-medium hover:shadow-lg transition-all"
          >
            Next Question →
          </button>
        )}
      </div>
    </div>
  );
}
