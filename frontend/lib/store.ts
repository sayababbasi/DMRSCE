import { create } from 'zustand';

export interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  timestamp: Date;
  sources?: Array<{ type: string; reference: string; text?: string }>;
}

interface AppState {
  // Auth
  user: { username: string; email: string } | null;
  isAuthenticated: boolean;
  
  // Chat
  messages: ChatMessage[];
  currentChatContext: { pdfId?: number; videoId?: string } | null;
  
  // UI State
  sidebarOpen: boolean;
  activeTab: 'pdf' | 'youtube' | 'chat' | 'summary';
  
  // Actions
  setUser: (user: { username: string; email: string } | null) => void;
  setAuthenticated: (isAuthenticated: boolean) => void;
  addMessage: (message: ChatMessage) => void;
  clearMessages: () => void;
  setChatContext: (context: { pdfId?: number; videoId?: string } | null) => void;
  setSidebarOpen: (open: boolean) => void;
  setActiveTab: (tab: 'pdf' | 'youtube' | 'chat' | 'summary') => void;
}

export const useAppStore = create<AppState>((set) => ({
  user: typeof window !== 'undefined' ? JSON.parse(localStorage.getItem('user') || 'null') : null,
  isAuthenticated: typeof window !== 'undefined' ? !!localStorage.getItem('token') : false,
  messages: [],
  currentChatContext: null,
  sidebarOpen: true,
  activeTab: 'chat',
  
  setUser: (user) => {
    set({ user });
    if (typeof window !== 'undefined') {
      if (user) {
        localStorage.setItem('user', JSON.stringify(user));
      } else {
        localStorage.removeItem('user');
      }
    }
  },
  setAuthenticated: (isAuthenticated) => set({ isAuthenticated }),
  addMessage: (message) => set((state) => ({ 
    messages: [...state.messages, message] 
  })),
  clearMessages: () => set({ messages: [] }),
  setChatContext: (context) => set({ currentChatContext: context }),
  setSidebarOpen: (open) => set({ sidebarOpen: open }),
  setActiveTab: (tab) => set({ activeTab: tab }),
}));

