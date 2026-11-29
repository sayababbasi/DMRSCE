'use client';

import React, { useEffect, useState } from 'react';
import { motion } from 'framer-motion';

const MotionDiv = motion.div as any;
const MotionSpan = motion.span as any;

interface LogoRevealProps {
  className?: string;
  size?: 'sm' | 'md' | 'lg';
  isStatic?: boolean;
}

export default function LogoReveal({ className = '', size = 'md', isStatic = false }: LogoRevealProps) {
  const [shouldAnimate, setShouldAnimate] = useState(false);

  useEffect(() => {
    if (isStatic) return;
    try {
      const seen = sessionStorage.getItem('dmrsce_logo_animated');
      if (!seen) {
        setShouldAnimate(true);
        sessionStorage.setItem('dmrsce_logo_animated', 'true');
      }
    } catch {
      // Fallback
    }
  }, [isStatic]);

  const heights = {
    sm: 'h-8 sm:h-9',
    md: 'h-10 sm:h-12',
    lg: 'h-14 sm:h-16',
  };

  if (!shouldAnimate || isStatic) {
    return (
      <div className={`inline-flex items-center gap-3 select-none ${className}`}>
        <img
          src="/dmrsce-logo.png"
          alt="DMRSCE"
          className={`${heights[size]} w-auto object-contain transition-transform duration-300 hover:scale-[1.02]`}
        />
      </div>
    );
  }

  return (
    <MotionDiv
      initial={{ opacity: 0, scale: 0.92, y: 8 }}
      animate={{ opacity: 1, scale: 1, y: 0 }}
      transition={{ duration: 0.85, ease: [0.16, 1, 0.3, 1] }}
      className={`inline-flex items-center gap-3 select-none ${className}`}
    >
      <div className="relative flex items-center">
        {/* Animated aura pulse on entry */}
        <MotionSpan
          initial={{ opacity: 0, scale: 0.8 }}
          animate={{ opacity: [0, 0.45, 0], scale: [0.8, 1.25, 1.4] }}
          transition={{ duration: 1.2, ease: 'easeOut' }}
          className="absolute inset-0 bg-violet-500/30 rounded-2xl filter blur-xl pointer-events-none"
        />

        <img
          src="/dmrsce-logo.png"
          alt="DMRSCE"
          className={`${heights[size]} w-auto object-contain`}
        />
      </div>
    </MotionDiv>
  );
}
