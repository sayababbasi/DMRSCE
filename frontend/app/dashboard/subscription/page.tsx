'use client';

import React, { useState } from 'react';
import { Check, Crown, Sparkles, ArrowRight } from 'lucide-react';
import {
  SAAS_PLANS,
  PLAN_COMPARISON_ROWS,
  PlanId,
  SaaSPlan,
} from '@/lib/saasData';
import { useSaaS } from '@/contexts/SaaSContext';
import { Card } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import { DemoBanner } from '@/components/ui/DemoBanner';
import { ConfirmModal } from '@/components/ui/ConfirmModal';
import toast from 'react-hot-toast';
import { useRouter } from 'next/navigation';

export default function SubscriptionPage() {
  const router = useRouter();
  const { currentPlanId, currentPlan, billingCycle, setBillingCycle, selectPlanPreview } =
    useSaaS();
  const [pendingPlan, setPendingPlan] = useState<SaaSPlan | null>(null);

  const handleConfirmSwitch = () => {
    if (!pendingPlan) return;
    selectPlanPreview(pendingPlan.id, billingCycle);
    toast.success(
      `UI Preview switched to ${pendingPlan.name}. No real billing or subscription change occurred.`
    );
    setPendingPlan(null);
  };

  const currentPrice =
    billingCycle === 'monthly' ? currentPlan.monthlyPrice : currentPlan.yearlyPricePerMonth;

  return (
    <div className="space-y-7 max-w-6xl mx-auto">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 tracking-tight">
            Subscription &amp; Plans
          </h1>
          <p className="text-sm text-slate-500 mt-1">
            Explore Free, Pro, and Premium SaaS tiers in UI preview mode
          </p>
        </div>
        <button
          onClick={() => router.push('/dashboard/billing')}
          className="px-4 py-2.5 rounded-xl bg-white border border-slate-200 hover:border-indigo-300 text-xs font-semibold text-slate-700 hover:text-indigo-700 transition-colors self-start sm:self-auto"
        >
          View Demo Billing &amp; Invoices →
        </button>
      </div>

      <DemoBanner />

      {/* Current Plan Summary */}
      <Card className="bg-gradient-to-r from-slate-900 to-indigo-950 text-white border-slate-800">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-6">
          <div className="space-y-2">
            <div className="flex items-center gap-2.5">
              <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-indigo-500/20 border border-indigo-400/30 text-indigo-200 text-xs font-bold">
                <Crown className="w-3.5 h-3.5" />
                Active UI Preview
              </span>
              <span className="text-xs text-slate-300 capitalize">
                {billingCycle} billing preview
              </span>
            </div>
            <h2 className="text-2xl sm:text-3xl font-extrabold">
              {currentPlan.name} Plan{' '}
              <span className="text-lg font-medium text-indigo-300">
                (${currentPrice}/mo preview)
              </span>
            </h2>
            <p className="text-sm text-slate-300 max-w-2xl">{currentPlan.tagline}</p>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 text-center">
            <div className="px-4 py-3 rounded-2xl bg-white/10 border border-white/10">
              <p className="text-lg font-extrabold">{currentPlan.quotas.pdfs}</p>
              <p className="text-[11px] text-slate-300">PDF Quota</p>
            </div>
            <div className="px-4 py-3 rounded-2xl bg-white/10 border border-white/10">
              <p className="text-lg font-extrabold">{currentPlan.quotas.videos}</p>
              <p className="text-[11px] text-slate-300">Video Quota</p>
            </div>
            <div className="px-4 py-3 rounded-2xl bg-white/10 border border-white/10 col-span-2 sm:col-span-1">
              <p className="text-lg font-extrabold">{currentPlan.quotas.storageMb} MB</p>
              <p className="text-[11px] text-slate-300">Storage Quota</p>
            </div>
          </div>
        </div>
      </Card>

      {/* Billing Cycle Toggle */}
      <div className="flex justify-center">
        <div className="inline-flex items-center gap-2 p-1.5 rounded-2xl bg-white border border-slate-200 shadow-sm">
          <button
            onClick={() => setBillingCycle('monthly')}
            className={`px-5 py-2 rounded-xl text-sm font-semibold transition-all ${
              billingCycle === 'monthly'
                ? 'bg-indigo-600 text-white shadow-sm'
                : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            Monthly
          </button>
          <button
            onClick={() => setBillingCycle('yearly')}
            className={`px-5 py-2 rounded-xl text-sm font-semibold transition-all flex items-center gap-2 ${
              billingCycle === 'yearly'
                ? 'bg-indigo-600 text-white shadow-sm'
                : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            Yearly
            <span
              className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${
                billingCycle === 'yearly'
                  ? 'bg-white/20 text-white'
                  : 'bg-emerald-100 text-emerald-700'
              }`}
            >
              Save 20%
            </span>
          </button>
        </div>
      </div>

      {/* Plan Cards */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {SAAS_PLANS.map((plan) => {
          const isCurrent = plan.id === currentPlanId;
          const price = billingCycle === 'monthly' ? plan.monthlyPrice : plan.yearlyPricePerMonth;
          const planOrder: Record<PlanId, number> = { free: 0, pro: 1, premium: 2 };
          const actionLabel = isCurrent
            ? 'Current Preview Plan'
            : planOrder[plan.id] > planOrder[currentPlanId]
            ? `Preview Upgrade to ${plan.name}`
            : `Preview Downgrade to ${plan.name}`;

          return (
            <Card
              key={plan.id}
              className={`flex flex-col justify-between transition-all ${
                isCurrent
                  ? 'border-2 border-indigo-600 ring-4 ring-indigo-500/10'
                  : plan.highlight
                  ? 'border-indigo-200'
                  : ''
              }`}
            >
              <div>
                <div className="flex items-center justify-between gap-2 mb-2">
                  <h3 className="text-xl font-bold text-slate-900">{plan.name}</h3>
                  {isCurrent ? (
                    <Badge variant="indigo" dot>
                      Selected
                    </Badge>
                  ) : plan.badge ? (
                    <Badge variant="teal">{plan.badge}</Badge>
                  ) : null}
                </div>
                <p className="text-xs sm:text-sm text-slate-500 mb-5">{plan.tagline}</p>

                <div className="mb-6 pb-5 border-b border-slate-100">
                  <div className="flex items-baseline gap-1.5">
                    <span className="text-3xl sm:text-4xl font-extrabold text-slate-900">
                      ${price}
                    </span>
                    <span className="text-xs text-slate-500">
                      / month (demo)
                    </span>
                  </div>
                </div>

                <ul className="space-y-2.5 mb-7">
                  {plan.features.map((feat) => (
                    <li key={feat} className="flex items-start gap-2.5 text-sm text-slate-700">
                      <Check className="w-4 h-4 text-indigo-600 mt-0.5 flex-shrink-0" />
                      <span>{feat}</span>
                    </li>
                  ))}
                </ul>
              </div>

              <button
                onClick={() => !isCurrent && setPendingPlan(plan)}
                disabled={isCurrent}
                className={`w-full py-3 px-4 rounded-xl text-sm font-semibold transition-all inline-flex items-center justify-center gap-2 ${
                  isCurrent
                    ? 'bg-slate-100 text-slate-500 cursor-default'
                    : 'bg-gradient-to-r from-indigo-600 to-violet-600 hover:from-indigo-700 hover:to-violet-700 text-white shadow-sm'
                }`}
              >
                {!isCurrent && <Sparkles className="w-4 h-4" />}
                {actionLabel}
                {!isCurrent && <ArrowRight className="w-4 h-4" />}
              </button>
            </Card>
          );
        })}
      </div>

      {/* Comparison Matrix */}
      <Card className="p-0 overflow-hidden">
        <div className="px-6 py-4 border-b border-slate-100 flex items-center justify-between">
          <div>
            <h3 className="text-base font-bold text-slate-900">Full Feature Comparison</h3>
            <p className="text-xs text-slate-500">
              UI preview specifications across Free, Pro, and Premium
            </p>
          </div>
          <Badge variant="default">Demo Matrix</Badge>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="bg-slate-50 border-b border-slate-200 text-xs uppercase tracking-wider text-slate-500">
                <th className="py-3 px-6 font-semibold">Feature</th>
                <th className="py-3 px-6 font-semibold">Free</th>
                <th className="py-3 px-6 font-semibold text-indigo-600">Pro</th>
                <th className="py-3 px-6 font-semibold">Premium</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-sm">
              {PLAN_COMPARISON_ROWS.map((row) => (
                <tr key={row.feature} className="hover:bg-slate-50/60">
                  <td className="py-3 px-6 font-medium text-slate-800">{row.feature}</td>
                  <td className="py-3 px-6 text-slate-600">{row.free}</td>
                  <td className="py-3 px-6 font-semibold text-indigo-700 bg-indigo-50/30">
                    {row.pro}
                  </td>
                  <td className="py-3 px-6 text-slate-700">{row.premium}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      <ConfirmModal
        isOpen={!!pendingPlan}
        onClose={() => setPendingPlan(null)}
        onConfirm={handleConfirmSwitch}
        variant="primary"
        title={`Switch UI Preview to ${pendingPlan?.name}?`}
        message={`This updates your local UI preview to the ${pendingPlan?.name} plan (${billingCycle}). No real payment, card charge, or backend subscription change will take place.`}
        confirmText={`Preview ${pendingPlan?.name}`}
      />
    </div>
  );
}
