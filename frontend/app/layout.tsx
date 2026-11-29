import type { Metadata } from 'next';
import { Inter } from 'next/font/google';
import './globals.css';
import { Toaster } from 'react-hot-toast';
import { AppProvider } from '@/contexts/AppContext';
import { SaaSProvider } from '@/contexts/SaaSContext';

const inter = Inter({ subsets: ['latin'] });

export const metadata: Metadata = {
  title: 'DMRSCE | Deep Multimodal Research & AI Workspace',
  description:
    'Local-first AI research assistant for PDF intelligence, YouTube video analysis, RAG citations, adaptive study tools, and code review.',
  icons: {
    icon: '/dmrsce-logo.png',
    apple: '/dmrsce-logo.png',
  },
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" suppressHydrationWarning={true}>
      <body className={inter.className} suppressHydrationWarning={true}>
        <AppProvider>
          <SaaSProvider>{children}</SaaSProvider>
        </AppProvider>
        <Toaster
          position="top-right"
          toastOptions={{
            duration: 4000,
            style: {
              background: '#0f172a',
              color: '#f8fafc',
              borderRadius: '12px',
              border: '1px solid #1e293b',
              fontSize: '14px',
              padding: '12px 16px',
            },
            success: {
              duration: 3000,
              iconTheme: {
                primary: '#10b981',
                secondary: '#ffffff',
              },
            },
            error: {
              duration: 4000,
              iconTheme: {
                primary: '#ef4444',
                secondary: '#ffffff',
              },
            },
          }}
        />
      </body>
    </html>
  );
}
