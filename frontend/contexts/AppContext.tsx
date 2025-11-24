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
}

interface AppContextType extends AppState {
  // Actions
  setUser: (user: User | null) => void;
  setAuthenticated: (isAuthenticated: boolean) => void;
  addMessage: (message: ChatMessage) => void;
  setMessages: (messages: ChatMessage[]) => void;
  clearMessages: () => void;
  setChatContext: (context: { pdfId?: number; videoId?: string } | null) => void;
  setSidebarOpen: (open: boolean) => void;
  setActiveTab: (tab: 'pdf' | 'youtube' | 'chat' | 'summary') => void;
  initializeAuth: () => void;
}

const AppContext = createContext<AppContextType | undefined>(undefined);

export function AppProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [isAuthenticated, setAuthenticated] = useState(false);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [currentChatContext, setChatContext] = useState<{ pdfId?: number; videoId?: string } | null>(null);
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [activeTab, setActiveTab] = useState<'pdf' | 'youtube' | 'chat' | 'summary'>('chat');

  // Initialize auth from localStorage
  const initializeAuth = useCallback(() => {
    if (typeof window !== 'undefined') {
      const token = authService.getToken();
      const storedUser = authService.getUser();
      
      if (token && storedUser) {
        setUser(storedUser);
        setAuthenticated(true);
      }
    }
  }, []);

  // Load messages from localStorage
  useEffect(() => {
    if (typeof window !== 'undefined') {
      const storedMessages = localStorage.getItem('chat-messages');
      if (storedMessages) {
        try {
          const parsed = JSON.parse(storedMessages);
          setMessages(parsed.map((msg: any) => ({
            ...msg,
            timestamp: new Date(msg.timestamp),
          })));
        } catch (e) {
          console.error('Failed to load messages:', e);
        }
      }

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
  }, []);

  // Save messages to localStorage
  useEffect(() => {
    if (typeof window !== 'undefined' && messages.length > 0) {
      localStorage.setItem('chat-messages', JSON.stringify(messages));
    }
  }, [messages]);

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
    if (typeof window !== 'undefined') {
      if (newUser) {
        localStorage.setItem('user', JSON.stringify(newUser));
      } else {
        localStorage.removeItem('user');
      }
    }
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

