import axios from 'axios';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Add token to requests
api.interceptors.request.use((config) => {
  if (typeof window !== 'undefined') {
    const token = localStorage.getItem('token');
    if (token) {
      // Ensure headers object exists
      if (!config.headers) {
        config.headers = {};
      }
      // Set Authorization header with Bearer token
      config.headers['Authorization'] = `Bearer ${token}`;
    } else {
      // Log warning if token is missing for authenticated endpoints
      if (config.url && !config.url.includes('/auth/login') && !config.url.includes('/auth/signup') && !config.url.includes('/health')) {
        console.warn('No token found in localStorage for request:', config.url);
      }
    }
  }
  return config;
}, (error) => {
  return Promise.reject(error);
});

// Handle token expiration and authentication errors
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      if (typeof window !== 'undefined') {
        console.warn('Authentication failed - clearing token and redirecting to login');
        localStorage.removeItem('token');
        localStorage.removeItem('user');
        // Only redirect if not already on login page
        if (window.location.pathname !== '/auth/login') {
          window.location.href = '/auth/login';
        }
      }
    }
    return Promise.reject(error);
  }
);

// Auth APIs
export const authAPI = {
  login: (username: string, password: string) =>
    api.post('/api/auth/login', { username, password }),
  signup: (username: string, email: string, password: string) =>
    api.post('/api/auth/signup', { username, email, password }),
};

// PDF APIs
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
  query: (query: string, pdfId?: number, topK?: number) =>
    api.post('/api/pdf/query', { query, pdf_id: pdfId, top_k: topK || 5 }),
  qa: (query: string, pdfId?: number, includeSources?: boolean) =>
    api.post('/api/pdf/qa', { query, pdf_id: pdfId, include_sources: includeSources ?? true }),
  summarize: (pdfId: number, summaryType?: string) =>
    api.post('/api/pdf/summarize', { pdf_id: pdfId, summary_type: summaryType || 'medium' }),
  list: () => api.get('/api/pdf/list'),
  get: (pdfId: number) => api.get(`/api/pdf/${pdfId}`),
};

// YouTube APIs
export const youtubeAPI = {
  process: (url: string, force?: boolean) =>
    api.post('/api/youtube/process', { url, force: force || false }),
  qa: (query: string, videoId?: string, includeSources?: boolean, saveHistory?: boolean) =>
    api.post('/api/youtube/qa', { 
      query, 
      youtube_video_id: videoId, 
      include_sources: includeSources ?? true,
      save_history: saveHistory ?? true,
      use_llm: true
      // user_id will be auto-detected from token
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
      // user_id will be auto-detected from token
    }, { signal: options?.signal }),
  getVideo: (videoId: string) => api.get(`/api/youtube/video/youtube/${videoId}`),
  list: () => api.get('/api/youtube/videos'),
  getSummary: (videoId: string, summaryType?: string, useSections?: boolean) =>
    api.get('/api/youtube/summary', {
      params: {
        youtube_video_id: videoId,
        summary_type: summaryType || 'medium',
        use_sections: useSections ?? false,
      },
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
};

// Chat APIs
export const chatAPI = {
  send: (message: string, context?: { pdf_id?: number; video_id?: string }) =>
    api.post('/api/chat', { message, ...context }),
  history: () => api.get('/api/chat/history'),
  clear: () => api.post('/api/chat/clear'),
};

// Speech APIs
export const speechAPI = {
  transcribe: (audioFile: File) => {
    const formData = new FormData();
    formData.append('audio', audioFile);
    return api.post('/api/speech/transcribe', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },
  synthesize: (text: string, voice?: string) =>
    api.post('/api/speech/synthesize', { text, voice: voice || 'default' }),
};

// Health check
export const healthCheck = () => api.get('/health');

export default api;
