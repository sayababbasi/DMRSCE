import React from 'react';
import { Info } from 'lucide-react';

interface DemoBannerProps {
  title?: string;
  message?: string;
  className?: string;
}

export const DemoBanner: React.FC<DemoBannerProps> = ({
  title = 'UI Preview Mode — No Real Billing',
  message = 'Subscription tiers, usage quotas, payment previews, and sample invoices on this page are frontend-only demonstrations. No payment gateway is connected and no real charges occur.',
  className = '',
}) => (
  <div
    className={`flex items-start gap-3 p-4 rounded-2xl bg-indigo-50/80 border border-indigo-200/80 text-indigo-950 ${className}`}
  >
    <div className="w-8 h-8 rounded-xl bg-indigo-100 text-indigo-700 flex items-center justify-center flex-shrink-0 mt-0.5">
      <Info className="w-4 h-4" />
    </div>
    <div className="text-xs sm:text-sm leading-relaxed">
      <div className="flex flex-wrap items-center gap-2 mb-0.5">
        <span className="font-bold text-indigo-900">{title}</span>
        <span className="px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider rounded-full bg-indigo-600 text-white">
          Demo UI
        </span>
      </div>
      <p className="text-indigo-800/90">{message}</p>
    </div>
  </div>
);
