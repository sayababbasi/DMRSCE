'use client';

import React, { useState } from 'react';
import {
  CreditCard,
  Receipt,
  Download,
  Eye,
  ShieldAlert,
  Crown,
  Calendar,
} from 'lucide-react';
import { useSaaS } from '@/contexts/SaaSContext';
import { DEMO_INVOICES, DemoInvoice } from '@/lib/saasData';
import { Card } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { Modal } from '@/components/ui/Modal';
import { DemoBanner } from '@/components/ui/DemoBanner';
import toast from 'react-hot-toast';
import { useRouter } from 'next/navigation';

export default function BillingPage() {
  const router = useRouter();
  const { currentPlan, billingCycle, demoPaymentMethod, updateDemoPaymentMethod } = useSaaS();

  const [editCardOpen, setEditCardOpen] = useState(false);
  const [selectedInvoice, setSelectedInvoice] = useState<DemoInvoice | null>(null);
  const [cardForm, setCardForm] = useState({
    brand: demoPaymentMethod.brand,
    last4: demoPaymentMethod.last4,
    expiry: demoPaymentMethod.expiry,
    holder: demoPaymentMethod.holder,
  });

  const price =
    billingCycle === 'monthly' ? currentPlan.monthlyPrice : currentPlan.yearlyPricePerMonth;

  const handleSaveDemoCard = (e: React.FormEvent) => {
    e.preventDefault();
    const cleanedLast4 = cardForm.last4.replace(/\D/g, '').slice(-4).padStart(4, '0');
    updateDemoPaymentMethod({
      brand: cardForm.brand || 'Visa (Demo)',
      last4: cleanedLast4,
      expiry: cardForm.expiry || '12/28',
      holder: cardForm.holder || 'Demo Cardholder',
    });
    setEditCardOpen(false);
    toast.success('Demo payment card preview updated (no real card stored)');
  };

  const handleDownloadSampleReceipt = (inv: DemoInvoice) => {
    const content = [
      'D-MRSCE DEMO RECEIPT (UI PREVIEW ONLY)',
      '=======================================',
      `Invoice ID: ${inv.id}`,
      `Date: ${inv.date}`,
      `Plan: ${inv.planName}`,
      `Billing Period: ${inv.period}`,
      `Amount: ${inv.amount}`,
      `Status: ${inv.status}`,
      '',
      'DISCLAIMER: This is a sample demonstration receipt.',
      'No real payment or financial transaction occurred.',
    ].join('\n');

    const blob = new Blob([content], { type: 'text/plain' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${inv.id}.txt`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
    toast.success('Sample demo receipt downloaded');
  };

  return (
    <div className="space-y-6 max-w-5xl mx-auto">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 tracking-tight">
            Billing &amp; Invoices
          </h1>
          <p className="text-sm text-slate-500 mt-1">
            Preview payment method formatting and sample billing history
          </p>
        </div>
        <Button variant="outline" size="sm" onClick={() => router.push('/dashboard/subscription')}>
          <Crown className="w-4 h-4 text-indigo-600" />
          Manage Plan Preview
        </Button>
      </div>

      <DemoBanner
        title="Demo Billing Center — UI Preview Only"
        message="All card details, pricing amounts, and invoice records on this page are static or local UI demonstrations. No payment processor or billing API is connected."
      />

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Current Billing Overview */}
        <Card className="space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-bold text-slate-900">Plan Summary (Preview)</h2>
            <Badge variant="indigo">Demo State</Badge>
          </div>
          <div className="p-4 rounded-2xl bg-slate-50 border border-slate-200/80 space-y-2">
            <div className="flex items-center justify-between">
              <span className="text-sm font-semibold text-slate-700">{currentPlan.name} Plan</span>
              <span className="text-lg font-extrabold text-slate-900">${price}/mo</span>
            </div>
            <p className="text-xs text-slate-500 capitalize">
              Cycle: {billingCycle} preview · Estimated charge: $0.00 (Demo)
            </p>
          </div>
          <div className="flex items-center gap-2 text-xs text-slate-500">
            <Calendar className="w-4 h-4 text-slate-400" />
            <span>Sample cycle: Nov 01, 2026 – Nov 30, 2026 (Placeholder)</span>
          </div>
        </Card>

        {/* Payment Method Preview */}
        <Card className="space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-bold text-slate-900">Payment Method Preview</h2>
            <Badge variant="amber">Mock Card</Badge>
          </div>

          <div className="p-5 rounded-2xl bg-gradient-to-br from-slate-900 via-slate-800 to-indigo-950 text-white shadow-lg space-y-4">
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold uppercase tracking-wider text-indigo-300">
                {demoPaymentMethod.brand}
              </span>
              <CreditCard className="w-5 h-5 text-slate-300" />
            </div>
            <p className="text-lg font-mono tracking-widest">
              •••• •••• •••• {demoPaymentMethod.last4}
            </p>
            <div className="flex items-center justify-between text-xs text-slate-300">
              <span>{demoPaymentMethod.holder}</span>
              <span>Exp {demoPaymentMethod.expiry}</span>
            </div>
          </div>

          <div className="flex justify-end">
            <Button
              variant="outline"
              size="sm"
              onClick={() => {
                setCardForm(demoPaymentMethod);
                setEditCardOpen(true);
              }}
            >
              Edit Demo Card Preview
            </Button>
          </div>
        </Card>
      </div>

      {/* Sample Billing History */}
      <Card className="p-0 overflow-hidden">
        <div className="px-6 py-4 border-b border-slate-100 flex flex-col sm:flex-row sm:items-center justify-between gap-2">
          <div className="flex items-center gap-2.5">
            <Receipt className="w-5 h-5 text-indigo-600" />
            <div>
              <h2 className="text-base font-bold text-slate-900">Sample Billing History</h2>
              <p className="text-xs text-slate-500">
                Placeholder invoices for UI presentation purposes
              </p>
            </div>
          </div>
          <Badge variant="default">Demo Data</Badge>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="bg-slate-50 border-b border-slate-200 text-xs uppercase tracking-wider text-slate-500">
                <th className="py-3 px-6 font-semibold">Invoice ID</th>
                <th className="py-3 px-6 font-semibold">Date</th>
                <th className="py-3 px-6 font-semibold">Plan</th>
                <th className="py-3 px-6 font-semibold">Amount</th>
                <th className="py-3 px-6 font-semibold">Status</th>
                <th className="py-3 px-6 font-semibold text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-sm">
              {DEMO_INVOICES.map((inv) => (
                <tr key={inv.id} className="hover:bg-slate-50/70">
                  <td className="py-3.5 px-6 font-mono text-xs font-semibold text-slate-800">
                    {inv.id}
                  </td>
                  <td className="py-3.5 px-6 text-slate-600 text-xs">{inv.date}</td>
                  <td className="py-3.5 px-6 text-slate-800 font-medium">{inv.planName}</td>
                  <td className="py-3.5 px-6 text-slate-700 font-semibold">{inv.amount}</td>
                  <td className="py-3.5 px-6">
                    <Badge variant={inv.status === 'Sample Paid' ? 'emerald' : 'indigo'}>
                      {inv.status}
                    </Badge>
                  </td>
                  <td className="py-3.5 px-6 text-right">
                    <div className="inline-flex items-center gap-1.5">
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => setSelectedInvoice(inv)}
                        title="Preview invoice"
                      >
                        <Eye className="w-3.5 h-3.5" />
                        View
                      </Button>
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => handleDownloadSampleReceipt(inv)}
                        title="Download sample receipt"
                      >
                        <Download className="w-3.5 h-3.5" />
                        .txt
                      </Button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      {/* Edit Demo Card Modal */}
      <Modal
        isOpen={editCardOpen}
        onClose={() => setEditCardOpen(false)}
        title="Edit Demo Payment Preview"
        subtitle="UI Simulation Only — Never enter real credit or debit card numbers"
        size="sm"
      >
        <form onSubmit={handleSaveDemoCard} className="space-y-4">
          <div className="p-3 rounded-xl bg-amber-50 border border-amber-200 flex items-start gap-2.5 text-xs text-amber-900">
            <ShieldAlert className="w-4 h-4 text-amber-600 flex-shrink-0 mt-0.5" />
            <span>
              Do not enter real payment credentials. Only placeholder last-4 digits and display labels are stored locally for UI preview.
            </span>
          </div>
          <Input
            label="Card Label (Demo)"
            value={cardForm.brand}
            onChange={(e) => setCardForm({ ...cardForm, brand: e.target.value })}
            placeholder="Visa (Demo)"
          />
          <Input
            label="Last 4 Digits (Placeholder)"
            value={cardForm.last4}
            maxLength={4}
            onChange={(e) => setCardForm({ ...cardForm, last4: e.target.value })}
            placeholder="4242"
          />
          <div className="grid grid-cols-2 gap-3">
            <Input
              label="Expiry (Demo)"
              value={cardForm.expiry}
              onChange={(e) => setCardForm({ ...cardForm, expiry: e.target.value })}
              placeholder="12/28"
            />
            <Input
              label="Cardholder Name"
              value={cardForm.holder}
              onChange={(e) => setCardForm({ ...cardForm, holder: e.target.value })}
              placeholder="Demo User"
            />
          </div>
          <div className="flex justify-end gap-2 pt-3 border-t border-slate-100">
            <Button type="button" variant="outline" size="sm" onClick={() => setEditCardOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" variant="primary" size="sm">
              Save Preview
            </Button>
          </div>
        </form>
      </Modal>

      {/* Invoice Preview Modal */}
      <Modal
        isOpen={!!selectedInvoice}
        onClose={() => setSelectedInvoice(null)}
        title="Sample Invoice Preview"
        subtitle="Demonstration record — no real transaction occurred"
        size="sm"
      >
        {selectedInvoice && (
          <div className="space-y-4 text-sm">
            <div className="p-4 rounded-xl bg-slate-50 border border-slate-200 space-y-2">
              <div className="flex justify-between">
                <span className="text-slate-500">Invoice ID</span>
                <span className="font-mono font-bold text-slate-900">{selectedInvoice.id}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">Date</span>
                <span className="font-medium text-slate-800">{selectedInvoice.date}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">Plan</span>
                <span className="font-medium text-slate-800">{selectedInvoice.planName}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">Period</span>
                <span className="font-medium text-slate-800">{selectedInvoice.period}</span>
              </div>
              <div className="flex justify-between pt-2 border-t border-slate-200">
                <span className="font-bold text-slate-900">Total</span>
                <span className="font-extrabold text-indigo-600">{selectedInvoice.amount}</span>
              </div>
            </div>
            <div className="flex justify-end gap-2">
              <Button
                variant="outline"
                size="sm"
                onClick={() => handleDownloadSampleReceipt(selectedInvoice)}
              >
                <Download className="w-4 h-4" />
                Download .txt
              </Button>
              <Button variant="primary" size="sm" onClick={() => setSelectedInvoice(null)}>
                Close
              </Button>
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
}
