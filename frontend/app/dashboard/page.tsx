'use client';

import { ChatInterface } from '@/components/chat/ChatInterface';

export default function DashboardPage() {
  return (
      <div className="w-full">
        <div className="mb-6 lg:mb-8">
          <h1 className="text-3xl lg:text-4xl font-bold text-gray-900 mb-2 bg-gradient-to-r from-primary-600 to-secondary-600 bg-clip-text text-transparent">
            AI Chat Assistant
          </h1>
          <p className="text-base lg:text-lg text-gray-600">Ask questions about your documents and videos</p>
        </div>
        <ChatInterface />
      </div>
  );
}

