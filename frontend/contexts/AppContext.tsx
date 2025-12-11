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
  currentChatContext: { pdfId?: number; videoId?: string } | null;

  // UI State
  sidebarOpen: boolean;
  activeTab: 'pdf' | 'youtube' | 'chat' | 'summary';
  refreshHistoryTrigger: number;
}

interface AppContextType extends AppState {
  // Actions
  setUser: (user: User | null) => void;
  setAuthenticated: (isAuthenticated: boolean) => void;
  addMessage: (message: ChatMessage) => void;
  setMessages: React.Dispatch<React.SetStateAction<ChatMessage[]>>;
  clearMessages: () => void;
  setChatContext: (context: { pdfId?: number; videoId?: string } | null) => void;
  setSidebarOpen: (open: boolean) => void;
  setActiveTab: (tab: 'pdf' | 'youtube' | 'chat' | 'summary') => void;
  initializeAuth: () => void;
  refreshHistoryTrigger: number;
  refreshHistory: () => void;
}

const AppContext = createContext<AppContextType | undefined>(undefined);

export function AppProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [isAuthenticated, setAuthenticated] = useState(false);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [currentChatContext, setChatContext] = useState<{ pdfId?: number; videoId?: string } | null>(null);
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [activeTab, setActiveTab] = useState<'pdf' | 'youtube' | 'chat' | 'summary'>('chat');
  const [refreshHistoryTrigger, setRefreshHistoryTrigger] = useState(0);
  const authInitializedRef = React.useRef(false);

  // ... (auth initialization code) ...

  const refreshHistory = useCallback(() => {
    setRefreshHistoryTrigger(prev => prev + 1);
  }, []);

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

  const value: AppContextType = {
    user,
    isAuthenticated,
    messages,
    currentChatContext,
    sidebarOpen,
    activeTab,
    setUser: handleSetUser,
    setAuthenticated,
    addMessage,
    setMessages,
    clearMessages,
    setChatContext,
    setSidebarOpen,
    setActiveTab,
    initializeAuth,
    refreshHistoryTrigger,
    refreshHistory,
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

