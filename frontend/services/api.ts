import axios from 'axios';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || '';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Helper function to get cookie value
const getCookie = (name: string): string | null => {
  if (typeof window === 'undefined') return null;
  const nameEQ = name + '=';
  const ca = document.cookie.split(';');
  for (let i = 0; i < ca.length; i++) {
    let c = ca[i];
    while (c.charAt(0) === ' ') c = c.substring(1, c.length);
    if (c.indexOf(nameEQ) === 0) return c.substring(nameEQ.length, c.length);
  }
  return null;
};

api.interceptors.request.use((config) => {
  // Ensure headers object exists
  if (!config.headers) {
    config.headers = {} as any;
  }

  // Read token from cookies and add to Authorization header
  const token = getCookie('access_token');
  if (token && token.trim()) {
    // Set Authorization header - use multiple methods to ensure it's set
    config.headers['Authorization'] = `Bearer ${token}`;
    config.headers['authorization'] = `Bearer ${token}`; // lowercase fallback
    if (config.headers.set) {
      config.headers.set('Authorization', `Bearer ${token}`);
    }
  } else {
    // Don't send request without token for protected routes (except auth routes)
    if (config.url && !config.url.includes('/auth/login') && !config.url.includes('/auth/signup') && !config.url.includes('/health')) {
      console.error('[API Request] Missing token for protected route:', config.url);
    }
  }
  return config;
}, (error) => {
  return Promise.reject(error);
});
// Helper function to delete cookie
const deleteCookie = (name: string): void => {
  if (typeof window === 'undefined') return;
  document.cookie = `${name}=;expires=Thu, 01 Jan 1970 00:00:00 UTC;path=/;`;
};

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      if (typeof window !== 'undefined') {
        console.warn('Authentication failed - clearing cookies and redirecting to login');
        deleteCookie('access_token');
        deleteCookie('token');
        if (window.location.pathname !== '/auth/login') {
          window.location.href = '/auth/login';
        }
      }
    }
    return Promise.reject(error);
  }
);

export const authAPI = {
  login: (username: string, password: string) =>
    api.post('/api/auth/login', { username, password }),
  signup: (username: string, email: string, password: string) =>
    api.post('/api/auth/signup', { username, email, password }),
  logout: () => api.post('/api/auth/logout'),
  getCurrentUser: () => api.get('/api/auth/me'),
};

export const pdfAPI = {
  upload: (file: File, onProgress?: (progress: number) => void) => {
    const formData = new FormData();
    formData.append('file', file);
    return api.post('/api/pdf/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      onUploadProgress: (progressEvent) => {
        if (onProgress && progressEvent.total) {
          const progress = Math.round((progressEvent.loaded * 100) / progressEvent.total);
          onProgress(progress);
        }
      },
    });
  },
  ask: (question: string, filename?: string, documentId?: number, topK?: number, chatHistory?: any[]) =>
    api.post('/api/pdf/ask', {
      question,
      filename,
      document_id: documentId,
      top_k: topK || 5,
      chat_history: chatHistory || []
    }),
  summarize: (filenameOrId: string | number, summaryType?: string, documentId?: number, force?: boolean) => {
    let filename = '';
    let docId = documentId;

    if (typeof filenameOrId === 'number') {
      docId = filenameOrId;
      filename = ""; // Empty string so backend skips filename lookup and uses document_id
    } else {
      filename = filenameOrId;
    }

    return api.post('/api/summarize/generate', {
      filename,
      summary_type: summaryType || 'medium',
      document_id: docId,
      force: force || false
    });
  },
  list: () => api.get('/api/pdf/list'),
  get: (pdfId: number) => api.get(`/api/pdf/${pdfId}`),
  delete: (pdfId: number) => api.delete(`/api/pdf/${pdfId}`),
  getQAHistory: (documentId?: number, limit?: number, offset?: number) =>
    api.get('/api/pdf/qa/history', {
      params: {
        document_id: documentId,
        limit: limit || 10,
        offset: offset || 0,
      }
    }),
};

export const youtubeAPI = {
  process: (url: string, force?: boolean) =>
    api.post('/api/youtube/process', { url, force: force || false }, {
      timeout: 60 * 60 * 1000, // 60 minutes timeout for video processing
    }),
  qa: (query: string, videoId?: string, includeSources?: boolean, saveHistory?: boolean, chatHistory?: any[]) =>
    api.post('/api/youtube/qa', {
      query,
      youtube_video_id: videoId,
      include_sources: includeSources ?? true,
      save_history: saveHistory ?? true,
      use_llm: true,
      chat_history: chatHistory || []
    }),
  summarize: (
    videoId: string,
    summaryType?: string,
    options?: { saveHistory?: boolean; useSections?: boolean; force?: boolean; signal?: AbortSignal }
  ) =>
    api.post('/api/youtube/summarize', {
      youtube_video_id: videoId,
      summary_type: summaryType || 'medium',
      save_history: options?.saveHistory ?? true,
      use_sections: options?.useSections ?? false,
      force: options?.force ?? false
    }, {
      signal: options?.signal,
      timeout: 60 * 60 * 1000, // 60 minutes timeout for summarization
    }),
  getVideo: (videoId: string) => api.get(`/api/youtube/video/youtube/${videoId}`),
  list: () => api.get('/api/youtube/videos'),
  getSummary: (videoId: string, summaryType?: string, useSections?: boolean) =>
    api.get('/api/youtube/summary', {
      params: {
        youtube_video_id: videoId,
        summary_type: summaryType || 'medium',
        use_sections: useSections ?? false
      }
    }),
  getQAHistory: (userId?: number, videoId?: string, limit?: number, offset?: number) => {
    const params: any = {
      youtube_video_id: videoId,
      limit: limit || 10,
      offset: offset || 0,
    };
    if (typeof userId === 'number') {
      params.user_id = userId;
    }
    return api.get('/api/youtube/qa/history', { params });
  },
  getSummaryHistory: (userId: number, videoId?: string) =>
    api.get('/api/youtube/summarize/history', {
      params: { user_id: userId, youtube_video_id: videoId }
    }),
  getTranscript: (videoId: string) =>
    api.get(`/api/youtube/transcript/${videoId}`),
};

export const chatAPI = {
  send: (message: string, context?: { pdf_id?: number; video_id?: string }) =>
    api.post('/api/chat', { message, ...context }),
  history: () => api.get('/api/chat/history'),
  clear: () => api.post('/api/chat/clear'),
};

export const speechAPI = {
  transcribe: (audioFile: File) => {
    const formData = new FormData();
    formData.append('audio', audioFile);
    return api.post('/api/speech/transcribe', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },
  synthesize: (text: string, voice?: string, language?: string, speakerIdx?: number) =>
    api.post('/api/speech/synthesize', {
      text,
      voice: voice || 'default',
      language: language || 'en',
      speaker_idx: speakerIdx !== undefined ? speakerIdx : undefined
    }, {
      responseType: 'blob' // Backend returns audio file directly
    }),
  getSpeakers: () => api.get('/api/speech/speakers'),
};

export const adminAPI = {
  getDashboard: () => api.get('/api/admin/dashboard'),
};

export const analyticsAPI = {
  getMetrics: () => api.get('/api/analytics/metrics'),
  getLatency: () => api.get('/api/analytics/latency'),
};

export const studyAPI: any = {
  generateFlashcards: (sourceType: string, sourceId: number, count?: number) =>
    api.post('/api/study/flashcards/generate', { source_type: sourceType, source_id: sourceId, count: count || 10 }),
  getFlashcards: (sourceType?: string, sourceId?: number, dueOnly?: boolean) =>
    api.get('/api/study/flashcards', { params: { source_type: sourceType, source_id: sourceId, due_only: dueOnly } }),
  reviewFlashcard: (cardId: number, correct: boolean) =>
    api.post(`/api/study/flashcards/${cardId}/review`, { correct }),
  startQuiz: (sourceType: string, sourceId: number, difficulty?: string, questionCount?: number) =>
    api.post('/api/study/quiz/start', { source_type: sourceType, source_id: sourceId, difficulty: difficulty || 'medium', question_count: questionCount || 5 }),
  answerQuestion: (sessionId: string, questionId: number, answerIndex: number) =>
    api.post(`/api/study/quiz/${sessionId}/answer`, { question_id: questionId, answer_index: answerIndex }),
  getQuizResults: (sessionId: string) =>
    api.get(`/api/study/quiz/${sessionId}/results`),
  getStudyAnalytics: () =>
    api.get('/api/study/analytics'),
};

export const codeAPI: any = {
  getProjects: () => api.get('/api/code/projects'),
  review: (code: string | undefined, language: string, messages: any[]) =>
    api.post('/api/code/review', { code, language, messages }),
};

export const healthCheck = () => api.get('/health');
export default api;
