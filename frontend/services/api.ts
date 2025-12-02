import axios from 'axios';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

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
    console.log('[API Request] Token added to Authorization header for:', config.url);
    console.log('[API Request] Full headers:', JSON.stringify(config.headers, null, 2));
  } else {
    console.warn('[API Request] No token found in cookies for request:', config.url);
    console.warn('[API Request] All cookies:', document.cookie);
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
  query: (query: string, pdfId?: number, topK?: number) =>
    api.post('/api/pdf/query', { query, pdf_id: pdfId, top_k: topK || 5 }),
  qa: (query: string, pdfId?: number, includeSources?: boolean) =>
    api.post('/api/pdf/qa', { query, pdf_id: pdfId, include_sources: includeSources ?? true }),
  summarize: (pdfId: number, summaryType?: string) =>
    api.post('/api/pdf/summarize', { pdf_id: pdfId, summary_type: summaryType || 'medium' }),
  list: () => api.get('/api/pdf/list'),
  get: (pdfId: number) => api.get(`/api/pdf/${pdfId}`),
};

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
    }),
  getSpeakers: () => api.get('/api/speech/speakers'),
};

export const healthCheck = () => api.get('/health');

export default api;
