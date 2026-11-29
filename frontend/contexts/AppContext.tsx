'use client';

import React, { createContext, useContext, useState, useEffect, ReactNode, useCallback } from 'react';
import { authService, User } from '@/services/auth';

export interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  timestamp: Date;
  sources?: Array<{ type: string; reference: string; text?: string }>;
}

interface AppState {
  // Auth
  user: User | null;
  isAuthenticated: boolean;

  // Chat
  messages: ChatMessage[];
  currentChatContext: { pdfId?: number; videoId?: string; codeId?: string } | null;

  // UI State
  sidebarOpen: boolean;
  activeTab: 'pdf' | 'youtube' | 'chat' | 'summary' | 'code';

  // History
  pdfHistory: any[];
  videoHistory: any[];

  // Processing
  isProcessing: boolean;
  processingType: 'video' | 'pdf' | null;
  abortController: AbortController | null;
}

interface AppContextType extends AppState {
  // Actions
  setUser: (user: User | null) => void;
  setAuthenticated: (isAuthenticated: boolean) => void;
  addMessage: (message: ChatMessage) => void;
  setMessages: React.Dispatch<React.SetStateAction<ChatMessage[]>>;
  clearMessages: () => void;
  setChatContext: (context: { pdfId?: number; videoId?: string; codeId?: string } | null) => void;
  setSidebarOpen: (open: boolean) => void;
  setActiveTab: (tab: 'pdf' | 'youtube' | 'chat' | 'summary' | 'code') => void;
  initializeAuth: () => void;

  // New Actions
  refreshHistory: () => Promise<void>;
  startProcessing: (type: 'video' | 'pdf') => void;
  cancelProcessing: () => void;
  closeChat: () => void;
}

import { pdfAPI, youtubeAPI } from '@/services/api';

const AppContext = createContext<AppContextType | undefined>(undefined);

export function AppProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [isAuthenticated, setAuthenticated] = useState(false);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [currentChatContext, setChatContext] = useState<{ pdfId?: number; videoId?: string; codeId?: string } | null>(null);
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [activeTab, setActiveTab] = useState<'pdf' | 'youtube' | 'chat' | 'summary' | 'code'>('chat');

  const [pdfHistory, setPdfHistory] = useState<any[]>([]);
  const [videoHistory, setVideoHistory] = useState<any[]>([]);
  const [isProcessing, setIsProcessing] = useState(false);
  const [processingType, setProcessingType] = useState<'video' | 'pdf' | null>(null);
  const [abortController, setAbortController] = useState<AbortController | null>(null);
  const authInitializedRef = React.useRef(false);

  // Initialize auth from cookies and fetch user info
  const initializeAuth = useCallback(async () => {
    // Prevent multiple simultaneous calls
    if (authInitializedRef.current) return;
    authInitializedRef.current = true;

    if (typeof window !== 'undefined') {
      const token = authService.getToken();

      if (token) {
        setAuthenticated(true);
        // Always try to fetch user info to ensure it's up to date
        try {
          const userInfo = await authService.getCurrentUser();
          if (userInfo) {
            setUser(userInfo);
          } else {
            // If fetching user fails, token might be invalid
            setAuthenticated(false);
            setUser(null);
          }
        } catch (error) {
          console.error('Failed to fetch user info:', error);
          setAuthenticated(false);
          setUser(null);
        }
      } else {
        setAuthenticated(false);
        setUser(null);
      }
    }

    authInitializedRef.current = false;
  }, []);

  // Load context from localStorage (but NOT messages - messages are loaded per context)
  useEffect(() => {
    if (typeof window !== 'undefined') {
      const storedContext = localStorage.getItem('chat-context');
      if (storedContext) {
        try {
          setChatContext(JSON.parse(storedContext));
        } catch (e) {
          console.error('Failed to load context:', e);
        }
      }

      initializeAuth();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Clear messages when context changes (don't persist messages across different videos/PDFs)
  useEffect(() => {
    // Messages should be loaded from API per context, not from localStorage
    // This ensures each video/PDF has its own separate chat history
    setMessages([]);
  }, [currentChatContext]);

  // Save context to localStorage
  useEffect(() => {
    if (typeof window !== 'undefined') {
      if (currentChatContext) {
        localStorage.setItem('chat-context', JSON.stringify(currentChatContext));
      } else {
        localStorage.removeItem('chat-context');
      }
    }
  }, [currentChatContext]);

  const addMessage = useCallback((message: ChatMessage) => {
    setMessages(prev => [...prev, message]);
  }, []);

  const clearMessages = useCallback(() => {
    setMessages([]);
    if (typeof window !== 'undefined') {
      localStorage.removeItem('chat-messages');
    }
  }, []);

  const handleSetUser = useCallback((newUser: User | null) => {
    setUser(newUser);
    // User stored in state only, not in localStorage (cookies only for auth)
  }, []);

  const refreshHistory = useCallback(async () => {
    if (!isAuthenticated) return;

    try {
      // Fetch concurrently
      const [videoRes, pdfRes] = await Promise.allSettled([
        youtubeAPI.list(),
        pdfAPI.list()
      ]);

      if (videoRes.status === 'fulfilled') {
        setVideoHistory(videoRes.value.data || []);
      }

      if (pdfRes.status === 'fulfilled') {
        setPdfHistory(pdfRes.value.data || []);
      }
    } catch (error) {
      console.error('Failed to refresh history:', error);
    }
  }, [isAuthenticated]);

  // Load history when auth changes
  useEffect(() => {
    if (isAuthenticated) {
      refreshHistory();
    } else {
      setPdfHistory([]);
      setVideoHistory([]);
    }
  }, [isAuthenticated, refreshHistory]);

  const startProcessing = useCallback((type: 'video' | 'pdf') => {
    const controller = new AbortController();
    setAbortController(controller);
    setIsProcessing(true);
    setProcessingType(type);
  }, []);

  const cancelProcessing = useCallback(() => {
    if (abortController) {
      abortController.abort();
      setAbortController(null);
    }
    setIsProcessing(false);
    setProcessingType(null);
  }, [abortController]);

  const closeChat = useCallback(() => {
    setChatContext(null);
    setActiveTab('chat'); // Reset to default or keep current?
    // Optionally redirect?
  }, []);

  const value: AppContextType = {
    user,
    isAuthenticated,
    messages,
    currentChatContext,
    sidebarOpen,
    activeTab,
    pdfHistory,
    videoHistory,
    isProcessing,
    processingType,
    abortController,
    setUser: handleSetUser,
    setAuthenticated,
    addMessage,
    setMessages,
    clearMessages,
    setChatContext,
    setSidebarOpen,
    setActiveTab,
    initializeAuth,
    refreshHistory,
    startProcessing,
    cancelProcessing,
    closeChat,
  };

  return <AppContext.Provider value={value}>{children}</AppContext.Provider>;
}

export function useApp() {
  const context = useContext(AppContext);
  if (context === undefined) {
    throw new Error('useApp must be used within an AppProvider');
  }
  return context;
}

