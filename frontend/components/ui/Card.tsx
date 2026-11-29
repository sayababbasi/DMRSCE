import React from 'react';
import { motion } from 'framer-motion';

interface CardProps {
  children: React.ReactNode;
  className?: string;
  hover?: boolean;
  onClick?: () => void;
}

export const Card: React.FC<CardProps> = ({
  children,
  className = '',
  hover = false,
  onClick,
}) => {
  const baseStyles = 'bg-white rounded-2xl shadow-sm p-6 border border-slate-200/80';

  if (hover && onClick) {
    const MotionDiv = motion.div as any;
    return (
      <MotionDiv
        whileHover={{ scale: 1.01, y: -2 }}
        whileTap={{ scale: 0.99 }}
        className={`${baseStyles} cursor-pointer transition-all duration-200 hover:shadow-md hover:border-indigo-200 ${className}`}
        onClick={onClick}
      >
        {children}
      </MotionDiv>
    );
  }

  return (
    <div className={`${baseStyles} ${hover ? 'hover:shadow-md transition-shadow duration-200' : ''} ${className}`}>
      {children}
    </div>
  );
};
