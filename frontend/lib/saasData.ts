export type PlanId = 'free' | 'pro' | 'premium';
export type BillingCycle = 'monthly' | 'yearly';

export interface SaaSPlan {
  id: PlanId;
  name: string;
  tagline: string;
  badge?: string;
  monthlyPrice: number;
  yearlyPricePerMonth: number;
  highlight?: boolean;
  ctaLabel: string;
  quotas: {
    pdfs: number;
    videos: number;
    queriesPerDay: number;
    flashcardDecks: number;
    codeReviewsPerDay: number;
    storageMb: number;
  };
  features: string[];
}

export const SAAS_PLANS: SaaSPlan[] = [
  {
    id: 'free',
    name: 'Free',
    tagline: 'Essential local AI research workspace for students and solo learners.',
    monthlyPrice: 0,
    yearlyPricePerMonth: 0,
    ctaLabel: 'Start Free',
    quotas: {
      pdfs: 10,
      videos: 10,
      queriesPerDay: 50,
      flashcardDecks: 5,
      codeReviewsPerDay: 15,
      storageMb: 250,
    },
    features: [
      'Up to 10 PDF documents indexed',
      'Up to 10 YouTube video transcripts',
      'Local RAG Q&A with source citations',
      'Short & Medium AI summaries',
      'Leitner Flashcards & Adaptive Quizzes',
      'Standard Voice STT/TTS support',
    ],
  },
  {
    id: 'pro',
    name: 'Pro',
    tagline: 'Built for heavy academic research, coding workflows, and exam prep.',
    badge: 'Most Popular',
    highlight: true,
    monthlyPrice: 19,
    yearlyPricePerMonth: 15,
    ctaLabel: 'Preview Pro Plan',
    quotas: {
      pdfs: 100,
      videos: 75,
      queriesPerDay: 500,
      flashcardDecks: 50,
      codeReviewsPerDay: 150,
      storageMb: 2500,
    },
    features: [
      'Up to 100 PDF documents indexed',
      'Up to 75 YouTube lectures & transcripts',
      'Detailed section-by-section summaries',
      'Unlimited Leitner flashcard reviews',
      'Monaco AI Code Review & bug diagnostics',
      'Priority local embedding & reranking queue',
    ],
  },
  {
    id: 'premium',
    name: 'Premium',
    tagline: 'Full-scale multimodal intelligence for labs, teams, and power users.',
    badge: 'Max Capacity',
    monthlyPrice: 49,
    yearlyPricePerMonth: 39,
    ctaLabel: 'Preview Premium Plan',
    quotas: {
      pdfs: 500,
      videos: 300,
      queriesPerDay: 2500,
      flashcardDecks: 250,
      codeReviewsPerDay: 1000,
      storageMb: 15000,
    },
    features: [
      '500+ PDFs & 300+ long-form videos',
      'Extended multi-turn RAG context memory',
      'Full RAG evaluation & latency analytics',
      'Voice synthesis & multilingual transcript tools',
      'Admin system telemetry & vector diagnostics',
      'Dedicated workspace presets & export tools',
    ],
  },
];

export interface ComparisonRow {
  feature: string;
  free: string;
  pro: string;
  premium: string;
}

export const PLAN_COMPARISON_ROWS: ComparisonRow[] = [
  { feature: 'Indexed PDF Library (UI Quota)', free: '10 PDFs', pro: '100 PDFs', premium: '500 PDFs' },
  { feature: 'YouTube Video Analysis (UI Quota)', free: '10 Videos', pro: '75 Videos', premium: '300 Videos' },
  { feature: 'RAG Q&A Citations & Snippets', free: 'Included', pro: 'Included', premium: 'Included' },
  { feature: 'Summary Depth Modes', free: 'Short & Medium', pro: 'Short, Medium, Detailed', premium: 'All + Section Timestamps' },
  { feature: 'Leitner Flashcards & Adaptive Quiz', free: 'Standard', pro: 'Expanded Decks', premium: 'Unlimited Decks' },
  { feature: 'AI Code Review Studio', free: '15 / day', pro: '150 / day', premium: '1,000 / day' },
  { feature: 'Voice Input (Whisper) & TTS Playback', free: 'Included', pro: 'Included', premium: 'Priority Queue' },
  { feature: 'Local Privacy (Zero External Data Leak)', free: '100% Local', pro: '100% Local', premium: '100% Local' },
  { feature: 'Evaluation & Latency Telemetry', free: 'Basic', pro: 'Standard', premium: 'Full Suite' },
];

export interface DemoInvoice {
  id: string;
  date: string;
  planName: string;
  amount: string;
  status: 'Sample Paid' | 'Demo Preview';
  period: string;
}

export const DEMO_INVOICES: DemoInvoice[] = [
  {
    id: 'DEMO-INV-2026-003',
    date: 'Nov 01, 2026',
    planName: 'Pro Plan (UI Preview)',
    amount: '$0.00 (Demo)',
    status: 'Demo Preview',
    period: 'Nov 01 – Nov 30, 2026',
  },
  {
    id: 'DEMO-INV-2026-002',
    date: 'Oct 01, 2026',
    planName: 'Free Tier (UI Preview)',
    amount: '$0.00 (Demo)',
    status: 'Sample Paid',
    period: 'Oct 01 – Oct 31, 2026',
  },
  {
    id: 'DEMO-INV-2026-001',
    date: 'Sep 01, 2026',
    planName: 'Free Tier (UI Preview)',
    amount: '$0.00 (Demo)',
    status: 'Sample Paid',
    period: 'Sep 01 – Sep 30, 2026',
  },
];

export const FAQ_ITEMS = [
  {
    q: 'Does D-MRSCE really run AI locally without sending my PDFs to third-party clouds?',
    a: 'Yes. D-MRSCE is architected around local LLM runners (Mistral / Llama), local embeddings, Whisper speech transcription, and Qdrant vector storage inside your own backend environment.',
  },
  {
    q: 'How accurate are the answers from PDFs and YouTube videos?',
    a: 'Every answer is powered by a hybrid retrieval and cross-reranking RAG pipeline. Responses include verifiable source cards showing exact document chunks or video transcript segments.',
  },
  {
    q: 'Are the Free, Pro, and Premium subscription plans connected to real billing?',
    a: 'No. All subscription tiers, pricing toggles, payment previews, and sample invoices are UI-only demonstrations. No payment gateway or real billing charge is connected.',
  },
  {
    q: 'What study and developer tools are included besides chat?',
    a: 'Beyond PDF and YouTube Q&A, D-MRSCE includes Short/Medium/Detailed summarization, Leitner Spaced Repetition Flashcards, Adaptive Quizzes, Voice STT/TTS, and a Monaco-powered AI Code Review workspace.',
  },
  {
    q: 'Can I switch between Short, Medium, and Detailed summaries?',
    a: 'Yes! For both PDFs and YouTube videos, you can switch summary depth anytime, inspect key takeaways and timestamped sections, listen via voice synthesis, or export as text.',
  },
];

export const HELP_GUIDES = [
  {
    id: 'pdf',
    title: 'PDF Document Intelligence',
    summary: 'Upload academic papers up to 50MB, index semantic chunks, ask grounded questions, and generate structured summaries.',
    steps: [
      'Open PDF Q&A from the sidebar and drag & drop your PDF document.',
      'Wait for chunking and vector indexing to complete.',
      'Click the Chat icon on any document to ask questions with source citations, or Summarize for takeaways.',
    ],
  },
  {
    id: 'youtube',
    title: 'YouTube Video Intelligence',
    summary: 'Turn any YouTube lecture into a searchable transcript, interactive chat, and multi-depth summary.',
    steps: [
      'Paste a YouTube URL or 11-character video ID into the YouTube Processor.',
      'Once transcribed and indexed, click Watch & Details, Transcribe, Summarize, or Chat.',
      'Inside Summaries, switch between Short, Medium, and Detailed modes or listen with Voice Playback.',
    ],
  },
  {
    id: 'study',
    title: 'Flashcards & Adaptive Quizzes',
    summary: 'Convert your uploaded PDFs and processed videos into active recall decks and difficulty-tuned quizzes.',
    steps: [
      'Choose any processed PDF or YouTube video as your source material.',
      'Generate 10 Leitner flashcards and review them across Box 1–5 mastery levels.',
      'Launch an Adaptive Quiz (Easy, Medium, Hard, or Adaptive) with instant explanations.',
    ],
  },
  {
    id: 'code',
    title: 'AI Code Review Studio',
    summary: 'Analyze snippets across Python, TypeScript, C++, Java, Go, Rust, SQL, and more with structured bug & score cards.',
    steps: [
      'Select your language (or Auto-Detect) in the Monaco editor.',
      'Paste your code and click Review code to receive overview, bugs, fixed code, and quality score.',
      'Ask follow-up questions directly in the side-by-side AI Review chat.',
    ],
  },
];
