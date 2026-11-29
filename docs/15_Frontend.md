# 15 -- Frontend Documentation

## Framework
Next.js 15 with App Router and TypeScript. Uses Tailwind CSS for styling, Framer Motion for animations.

---

## Pages and Routing

### Landing Page (/)
File: app/page.tsx
- Hero section: "Your Second Super Brain" headline with gradient text
- Feature cards: PDF Intelligence, YouTube Analysis, Local Privacy
- Handles authentication state: if logged in, Get Started -> /dashboard; else -> /auth/login
- Animations: Framer Motion fade-in-up, hover effects on feature cards
- Background blobs: decorative gradient blobs (rose, teal)

### Login Page (/auth/login)
File: app/auth/login/page.tsx
- Form: username, password fields
- Calls authAPI.login() -> saves token to cookie
- On success: router.push('/dashboard')
- Error: displays error message

### Signup Page (/auth/signup)
File: app/auth/signup/page.tsx
- Form: username, email, password fields
- Calls authAPI.signup() -> then auto-logs in
- On success: router.push('/dashboard')

### Dashboard (/dashboard)
File: app/dashboard/page.tsx
- Main application view after login
- Uses DashboardLayout (sidebar + content area)
- Active tab determines what content area shows:
  - 'pdf': PDF upload + list + chat
  - 'youtube': YouTube URL input + list + chat
  - 'chat': Raw chat interface
  - 'summary': Summary view
  - 'code': Code review with Monaco editor

---

## Global State (AppContext)

File: contexts/AppContext.tsx

State managed:
- user: {username, email, id, is_active, is_admin}
- isAuthenticated: boolean
- messages: ChatMessage[] (current conversation)
- currentChatContext: {pdfId?, videoId?, codeId?}
- sidebarOpen: boolean
- activeTab: 'pdf'|'youtube'|'chat'|'summary'|'code'
- pdfHistory: array of PDF document objects
- videoHistory: array of YouTube video objects
- isProcessing: boolean (video/PDF being processed)
- processingType: 'video'|'pdf'|null
- abortController: AbortController|null (for cancellation)

Key behaviors:
- On mount: reads cookie, calls /api/auth/me to restore session
- On currentChatContext change: clears messages (each document has separate chat)
- On isAuthenticated change: loads/clears pdfHistory and videoHistory
- Chat context saved to localStorage (survives page refresh)

---

## API Service (services/api.ts)

### Axios Instance Setup
- Base URL: NEXT_PUBLIC_API_URL env var (empty string in dev, proxied via next.config.js)
- Request interceptor: reads access_token cookie -> adds Authorization: Bearer header
- Response interceptor: on 401 -> delete cookie -> redirect to /auth/login

### API Namespaces

authAPI:
- login(username, password) -> POST /api/auth/login
- signup(username, email, password) -> POST /api/auth/signup
- logout() -> POST /api/auth/logout
- getCurrentUser() -> GET /api/auth/me

pdfAPI:
- upload(file, onProgress) -> POST /api/pdf/upload (multipart)
- ask(question, filename, documentId, topK, chatHistory) -> POST /api/pdf/ask
- summarize(filenameOrId, summaryType, documentId, force) -> POST /api/summarize/generate
- list() -> GET /api/pdf/list
- get(pdfId) -> GET /api/pdf/{pdfId}
- delete(pdfId) -> DELETE /api/pdf/{pdfId}
- getQAHistory(documentId, limit, offset) -> GET /api/pdf/qa/history

youtubeAPI:
- process(url, force) -> POST /api/youtube/process (60min timeout)
- qa(query, videoId, includeSources, saveHistory, chatHistory) -> POST /api/youtube/qa
- summarize(videoId, summaryType, options) -> POST /api/youtube/summarize (60min timeout)
- getVideo(videoId) -> GET /api/youtube/video/youtube/{videoId}
- list() -> GET /api/youtube/videos
- getSummary(videoId, summaryType) -> GET /api/youtube/summary
- getQAHistory(userId, videoId, limit, offset) -> GET /api/youtube/qa/history
- getTranscript(videoId) -> GET /api/youtube/transcript/{videoId}

speechAPI:
- transcribe(audioFile) -> POST /api/speech/transcribe (multipart)
- synthesize(text, voice, language, speakerIdx) -> POST /api/speech/synthesize (returns audio blob)
- getSpeakers() -> GET /api/speech/speakers

studyAPI:
- generateFlashcards(sourceType, sourceId, count) -> POST /api/study/flashcards/generate
- getFlashcards(sourceType, sourceId, dueOnly) -> GET /api/study/flashcards
- reviewFlashcard(cardId, correct) -> POST /api/study/flashcards/{cardId}/review
- startQuiz(sourceType, sourceId, difficulty, questionCount) -> POST /api/study/quiz/start
- answerQuestion(sessionId, questionId, answerIndex) -> POST /api/study/quiz/{sessionId}/answer
- getQuizResults(sessionId) -> GET /api/study/quiz/{sessionId}/results
- getStudyAnalytics() -> GET /api/study/analytics

codeAPI:
- getProjects() -> GET /api/code/projects
- review(code, language, messages) -> POST /api/code/review

---

## Key Components

### DashboardLayout
File: components/layout/DashboardLayout.tsx
- Fixed sidebar on left (collapsible)
- Main content area on right
- Responsive: sidebar collapses on mobile

### Sidebar
File: components/layout/Sidebar.tsx
- Navigation tabs: PDF, YouTube, Chat, Summary, Code
- Shows list of uploaded PDFs and YouTube videos
- Clicking a document: sets currentChatContext, switches to chat tab

### ChatInterface
File: components/chat/ChatInterface.tsx
- Message list with user (right-aligned) and assistant (left-aligned) bubbles
- Source citations displayed below assistant messages
- Text input + send button
- Voice recorder button (mic icon)
- Voice player button (speaker icon) for last assistant message
- Loads chat history from API on context change

### VoiceRecorder
File: components/voice/VoiceRecorder.tsx
- Uses MediaRecorder API (browser built-in)
- Records audio in WebM format
- On stop: sends to POST /api/speech/transcribe
- On success: fills chat input with transcribed text

### VoicePlayer
File: components/voice/VoicePlayer.tsx
- Calls POST /api/speech/synthesize with answer text
- Response is audio blob (WAV/MP3)
- Creates URL.createObjectURL(blob) -> HTML5 Audio element
- Plays audio in browser

### PDFUpload
File: components/pdf/PDFUpload.tsx
- Uses react-dropzone for drag-and-drop
- Shows upload progress via onUploadProgress callback
- On success: refreshHistory(), setChatContext({pdfId: id})

### YouTubeProcessor
File: components/youtube/YouTubeProcessor.tsx
- URL text input with paste support
- Process button with loading state
- Shows processing stages: downloading, transcribing, embedding
- Supports cancellation via AbortController
- On success: refreshHistory(), setChatContext({videoId: ytId})

---

## Dependencies and Their Roles

| Dependency | Purpose |
|-----------|---------|
| next 15.0 | App Router, SSR, routing |
| react 19.0 | UI component library |
| typescript 5.3 | Type safety |
| tailwindcss 3.3.6 | CSS utility classes |
| axios 1.6.2 | HTTP client with interceptors |
| framer-motion 10.16 | Animations and transitions |
| zustand 4.4.7 | Some local state management |
| recharts 3.8.1 | Admin analytics charts |
| lucide-react | SVG icon library (Brain, FileText, Video etc.) |
| @monaco-editor/react 4.7.0 | VS Code editor for code review |
| @xyflow/react 12.11 | Concept map node-edge graph |
| react-dropzone 14.2.3 | PDF drag-and-drop upload |
| react-hot-toast 2.4.1 | Toast notification popups |
| canvas-confetti 1.9.4 | Confetti animation on high quiz scores |
| date-fns 2.30 | Date formatting for timestamps |

---

## Performance Considerations

### Memory Limit
package.json dev/build scripts use:
  node --max-old-space-size=4096
Allows Node.js to use up to 4GB RAM (prevents OOM during Next.js build with AI-heavy UI)

### API Timeouts
- YouTube process: 60 minute timeout (video downloads + transcription are slow)
- YouTube summarize: 60 minute timeout

### Auth State Initialization
- Uses useRef (authInitializedRef) to prevent multiple simultaneous auth checks
- Prevents race condition when multiple effects trigger initializeAuth

### Message Clearing
- useEffect watching currentChatContext -> setMessages([])
- Each document has its own isolated chat history
- No cross-contamination between PDF and YouTube chats
