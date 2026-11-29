import React from 'react';
import { LucideIcon } from 'lucide-react';

interface EmptyStateProps {
  icon: LucideIcon;
  title: string;
  description: string;
  action?: React.ReactNode;
  className?: string;
}

export const EmptyState: React.FC<EmptyStateProps> = ({
  icon: Icon,
  title,
  description,
  action,
  className = '',
}) => (
  <div className={`text-center py-12 px-6 rounded-2xl border border-dashed border-slate-200 bg-slate-50/60 ${className}`}>
    <div className="w-14 h-14 mx-auto mb-4 rounded-2xl bg-white border border-slate-200 shadow-sm flex items-center justify-center text-slate-400">
      <Icon className="w-7 h-7" />
    </div>
    <h3 className="text-base font-bold text-slate-800 mb-1.5">{title}</h3>
    <p className="text-sm text-slate-500 max-w-md mx-auto mb-5 leading-relaxed">{description}</p>
    {action && <div className="flex justify-center">{action}</div>}
  </div>
);
