'use client';

import React, { createContext, useContext, useState, useEffect, useCallback, ReactNode } from 'react';
import { PlanId, BillingCycle, SAAS_PLANS, SaaSPlan } from '@/lib/saasData';

export interface AppNotification {
  id: string;
  title: string;
  description: string;
  time: string;
  read: boolean;
  type: 'info' | 'success' | 'warning';
  href?: string;
  isDemo?: boolean;
}

export interface DemoPaymentMethod {
  brand: string;
  last4: string;
  expiry: string;
  holder: string;
}

export interface WorkspacePreferences {
  compactMode: boolean;
  autoScrollChat: boolean;
  showSourceSnippets: boolean;
  voiceAutoDetect: boolean;
  emailDigestPreview: boolean;
  productUpdatesPreview: boolean;
  institutionTag: string;
  bio: string;
}

interface SaaSContextType {
  currentPlanId: PlanId;
  currentPlan: SaaSPlan;
  billingCycle: BillingCycle;
  demoPaymentMethod: DemoPaymentMethod;
  notifications: AppNotification[];
  unreadCount: number;
  preferences: WorkspacePreferences;
  selectPlanPreview: (planId: PlanId, cycle?: BillingCycle) => void;
  setBillingCycle: (cycle: BillingCycle) => void;
  updateDemoPaymentMethod: (method: DemoPaymentMethod) => void;
  updatePreferences: (patch: Partial<WorkspacePreferences>) => void;
  markNotificationRead: (id: string) => void;
  markAllNotificationsRead: () => void;
  addNotification: (notif: Omit<AppNotification, 'id' | 'read' | 'time'>) => void;
  clearNotifications: () => void;
}

const DEFAULT_PREFERENCES: WorkspacePreferences = {
  compactMode: false,
  autoScrollChat: true,
  showSourceSnippets: true,
  voiceAutoDetect: true,
  emailDigestPreview: true,
  productUpdatesPreview: false,
  institutionTag: 'Academic Research Workspace',
  bio: 'Multimodal researcher exploring PDFs, lecture transcripts, and code with local AI.',
};

const DEFAULT_NOTIFICATIONS: AppNotification[] = [
  {
    id: 'welcome-workspace',
    title: 'D-MRSCE Workspace Ready',
    description: 'Local RAG retrieval, YouTube transcription, and study tools are active.',
    time: 'Just now',
    read: false,
    type: 'success',
    href: '/dashboard',
  },
  {
    id: 'demo-saas-notice',
    title: 'SaaS Billing Preview Mode',
    description: 'Plan switching and sample invoices are UI-only previews with no real charges.',
    time: 'Today',
    read: false,
    type: 'info',
    href: '/dashboard/subscription',
    isDemo: true,
  },
];

const STORAGE_KEY = 'dmrsce-saas-ui-state';

const SaaSContext = createContext<SaaSContextType | undefined>(undefined);

export function SaaSProvider({ children }: { children: ReactNode }) {
  const [currentPlanId, setCurrentPlanId] = useState<PlanId>('free');
  const [billingCycle, setBillingCycle] = useState<BillingCycle>('monthly');
  const [demoPaymentMethod, setDemoPaymentMethod] = useState<DemoPaymentMethod>({
    brand: 'Visa (Demo)',
    last4: '4242',
    expiry: '12/28',
    holder: 'Demo Cardholder',
  });
  const [notifications, setNotifications] = useState<AppNotification[]>(DEFAULT_NOTIFICATIONS);
  const [preferences, setPreferences] = useState<WorkspacePreferences>(DEFAULT_PREFERENCES);
  const [hydrated, setHydrated] = useState(false);

  useEffect(() => {
    if (typeof window === 'undefined') return;
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (raw) {
        const parsed = JSON.parse(raw);
        if (parsed.currentPlanId && ['free', 'pro', 'premium'].includes(parsed.currentPlanId)) {
          setCurrentPlanId(parsed.currentPlanId);
        }
        if (parsed.billingCycle && ['monthly', 'yearly'].includes(parsed.billingCycle)) {
          setBillingCycle(parsed.billingCycle);
        }
        if (parsed.demoPaymentMethod) {
          setDemoPaymentMethod(parsed.demoPaymentMethod);
        }
        if (Array.isArray(parsed.notifications)) {
          setNotifications(parsed.notifications);
        }
        if (parsed.preferences) {
          setPreferences({ ...DEFAULT_PREFERENCES, ...parsed.preferences });
        }
      }
    } catch (e) {
      console.error('Failed to hydrate SaaS UI state:', e);
    } finally {
      setHydrated(true);
    }
  }, []);

  useEffect(() => {
    if (!hydrated || typeof window === 'undefined') return;
    try {
      localStorage.setItem(
        STORAGE_KEY,
        JSON.stringify({
          currentPlanId,
          billingCycle,
          demoPaymentMethod,
          notifications,
          preferences,
        })
      );
    } catch (e) {
      console.error('Failed to persist SaaS UI state:', e);
    }
  }, [currentPlanId, billingCycle, demoPaymentMethod, notifications, preferences, hydrated]);

  const currentPlan = SAAS_PLANS.find((p) => p.id === currentPlanId) || SAAS_PLANS[0];

  const addNotification = useCallback(
    (notif: Omit<AppNotification, 'id' | 'read' | 'time'>) => {
      const newItem: AppNotification = {
        ...notif,
        id: `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`,
        read: false,
        time: 'Just now',
      };
      setNotifications((prev) => [newItem, ...prev].slice(0, 15));
    },
    []
  );

  const selectPlanPreview = useCallback(
    (planId: PlanId, cycle?: BillingCycle) => {
      setCurrentPlanId(planId);
      if (cycle) setBillingCycle(cycle);
      const plan = SAAS_PLANS.find((p) => p.id === planId);
      addNotification({
        title: `UI Plan Preview: ${plan?.name || planId}`,
        description: 'Preview updated locally. No real payment or backend subscription change occurred.',
        type: 'info',
        href: '/dashboard/subscription',
        isDemo: true,
      });
    },
    [addNotification]
  );

  const updateDemoPaymentMethod = useCallback(
    (method: DemoPaymentMethod) => {
      setDemoPaymentMethod(method);
      addNotification({
        title: 'Demo Payment Card Updated',
        description: `UI preview card set to ${method.brand} •••• ${method.last4}. No real card is stored.`,
        type: 'info',
        href: '/dashboard/billing',
        isDemo: true,
      });
    },
    [addNotification]
  );

  const updatePreferences = useCallback((patch: Partial<WorkspacePreferences>) => {
    setPreferences((prev) => ({ ...prev, ...patch }));
  }, []);

  const markNotificationRead = useCallback((id: string) => {
    setNotifications((prev) => prev.map((n) => (n.id === id ? { ...n, read: true } : n)));
  }, []);

  const markAllNotificationsRead = useCallback(() => {
    setNotifications((prev) => prev.map((n) => ({ ...n, read: true })));
  }, []);

  const clearNotifications = useCallback(() => {
    setNotifications([]);
  }, []);

  const unreadCount = notifications.filter((n) => !n.read).length;

  return (
    <SaaSContext.Provider
      value={{
        currentPlanId,
        currentPlan,
        billingCycle,
        demoPaymentMethod,
        notifications,
        unreadCount,
        preferences,
        selectPlanPreview,
        setBillingCycle,
        updateDemoPaymentMethod,
        updatePreferences,
        markNotificationRead,
        markAllNotificationsRead,
        addNotification,
        clearNotifications,
      }}
    >
      {children}
    </SaaSContext.Provider>
  );
}

export function useSaaS() {
  const ctx = useContext(SaaSContext);
  if (!ctx) {
    throw new Error('useSaaS must be used within a SaaSProvider');
  }
  return ctx;
}
