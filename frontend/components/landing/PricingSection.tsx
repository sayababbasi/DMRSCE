'use client';

import React, { useState } from 'react';
import { useRouter } from 'next/navigation';
import { Check, Sparkles, Info } from 'lucide-react';
import { SAAS_PLANS, PLAN_COMPARISON_ROWS, BillingCycle, PlanId } from '@/lib/saasData';
import { useApp } from '@/contexts/AppContext';
import { useSaaS } from '@/contexts/SaaSContext';

export const PricingSection: React.FC = () => {
  const router = useRouter();
  const { isAuthenticated } = useApp();
  const { selectPlanPreview } = useSaaS();
  const [billing, setBilling] = useState<BillingCycle>('monthly');

  const handleSelectPlan = (planId: PlanId) => {
    selectPlanPreview(planId, billing);
    if (isAuthenticated) {
      router.push('/dashboard/subscription');
    } else {
      router.push('/auth/signup');
    }
  };

  return (
    <section id="pricing" className="py-24 bg-slate-50 relative">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="text-center max-w-3xl mx-auto mb-12">
          <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-indigo-50 border border-indigo-100 text-indigo-600 text-xs font-bold uppercase tracking-wider mb-4">
            <Sparkles className="w-3.5 h-3.5" />
            Flexible SaaS Tiers
          </span>
          <h2 className="text-3xl sm:text-4xl font-bold text-slate-900 mb-4">
            Plans Designed for Every Research Scale
          </h2>
          <p className="text-slate-600 text-lg">
            Start free with local multimodal AI or preview Pro and Premium workflows.
          </p>

          {/* Monthly / Yearly Toggle */}
          <div className="mt-8 inline-flex items-center gap-2 p-1.5 rounded-2xl bg-white border border-slate-200 shadow-sm">
            <button
              onClick={() => setBilling('monthly')}
              className={`px-5 py-2 rounded-xl text-sm font-semibold transition-all ${
                billing === 'monthly'
                  ? 'bg-indigo-600 text-white shadow-sm'
                  : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              Monthly
            </button>
            <button
              onClick={() => setBilling('yearly')}
              className={`px-5 py-2 rounded-xl text-sm font-semibold transition-all flex items-center gap-2 ${
                billing === 'yearly'
                  ? 'bg-indigo-600 text-white shadow-sm'
                  : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              Yearly
              <span
                className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${
                  billing === 'yearly'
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
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8 items-stretch mb-16">
          {SAAS_PLANS.map((plan) => {
            const price = billing === 'monthly' ? plan.monthlyPrice : plan.yearlyPricePerMonth;
            return (
              <div
                key={plan.id}
                className={`rounded-3xl p-8 flex flex-col justify-between transition-all duration-300 ${
                  plan.highlight
                    ? 'bg-slate-900 text-white border-2 border-indigo-500 shadow-2xl shadow-indigo-950/20 lg:-translate-y-2'
                    : 'bg-white text-slate-900 border border-slate-200 shadow-sm hover:shadow-xl'
                }`}
              >
                <div>
                  <div className="flex items-center justify-between gap-2 mb-3">
                    <h3 className="text-xl font-bold">{plan.name}</h3>
                    {plan.badge && (
                      <span
                        className={`text-[11px] font-bold px-3 py-1 rounded-full ${
                          plan.highlight
                            ? 'bg-indigo-500 text-white'
                            : 'bg-indigo-50 text-indigo-700 border border-indigo-100'
                        }`}
                      >
                        {plan.badge}
                      </span>
                    )}
                  </div>
                  <p className={`text-sm mb-6 ${plan.highlight ? 'text-slate-300' : 'text-slate-600'}`}>
                    {plan.tagline}
                  </p>

                  <div className="mb-6 pb-6 border-b border-slate-200/20">
                    <div className="flex items-baseline gap-1.5">
                      <span className="text-4xl font-extrabold">${price}</span>
                      <span className={`text-sm ${plan.highlight ? 'text-slate-400' : 'text-slate-500'}`}>
                        / month{billing === 'yearly' && price > 0 ? ' (billed yearly)' : ''}
                      </span>
                    </div>
                  </div>

                  <ul className="space-y-3 mb-8">
                    {plan.features.map((feat) => (
                      <li key={feat} className="flex items-start gap-2.5 text-sm">
                        <Check
                          className={`w-4 h-4 mt-0.5 flex-shrink-0 ${
                            plan.highlight ? 'text-teal-400' : 'text-indigo-600'
                          }`}
                        />
                        <span className={plan.highlight ? 'text-slate-200' : 'text-slate-700'}>
                          {feat}
                        </span>
                      </li>
                    ))}
                  </ul>
                </div>

                <button
                  onClick={() => handleSelectPlan(plan.id)}
                  className={`w-full py-3.5 px-5 rounded-xl font-semibold text-sm transition-all ${
                    plan.highlight
                      ? 'bg-gradient-to-r from-indigo-500 to-violet-500 hover:from-indigo-600 hover:to-violet-600 text-white shadow-lg shadow-indigo-950/30'
                      : 'bg-slate-900 hover:bg-indigo-600 text-white'
                  }`}
                >
                  {isAuthenticated ? `Preview ${plan.name} Tier` : plan.ctaLabel}
                </button>
              </div>
            );
          })}
        </div>

        {/* Comparison Table */}
        <div className="bg-white rounded-3xl border border-slate-200 shadow-sm overflow-hidden">
          <div className="px-6 py-5 border-b border-slate-200 flex flex-col sm:flex-row sm:items-center justify-between gap-2">
            <div>
              <h3 className="text-lg font-bold text-slate-900">Plan Feature Comparison</h3>
              <p className="text-xs text-slate-500">
                Compare UI workspace quotas and included multimodal capabilities
              </p>
            </div>
            <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-indigo-700 bg-indigo-50 border border-indigo-100 px-3 py-1 rounded-full self-start sm:self-auto">
              <Info className="w-3.5 h-3.5" />
              UI Preview Catalog — No Real Billing
            </span>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="bg-slate-50/80 border-b border-slate-200 text-xs uppercase tracking-wider text-slate-500">
                  <th className="py-3.5 px-6 font-semibold">Capability</th>
                  <th className="py-3.5 px-6 font-semibold">Free</th>
                  <th className="py-3.5 px-6 font-semibold text-indigo-600">Pro</th>
                  <th className="py-3.5 px-6 font-semibold">Premium</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 text-sm">
                {PLAN_COMPARISON_ROWS.map((row) => (
                  <tr key={row.feature} className="hover:bg-slate-50/60 transition-colors">
                    <td className="py-3.5 px-6 font-medium text-slate-800">{row.feature}</td>
                    <td className="py-3.5 px-6 text-slate-600">{row.free}</td>
                    <td className="py-3.5 px-6 font-semibold text-indigo-700 bg-indigo-50/30">
                      {row.pro}
                    </td>
                    <td className="py-3.5 px-6 text-slate-700">{row.premium}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </section>
  );
};
