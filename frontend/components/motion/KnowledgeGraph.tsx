'use client';

import React, { useEffect, useRef } from 'react';

interface KnowledgeGraphProps {
  className?: string;
  interactive?: boolean;
}

interface Node {
  x: number;
  y: number;
  vx: number;
  vy: number;
  radius: number;
  label: string;
  type: 'doc' | 'video' | 'concept' | 'query' | 'answer';
  color: string;
}

const NODE_TYPES = [
  { type: 'doc', label: 'PDF Paper', color: '#6366f1' },
  { type: 'video', label: 'Lecture Video', color: '#8b5cf6' },
  { type: 'concept', label: 'Semantic Chunk', color: '#a855f7' },
  { type: 'query', label: 'Hybrid Rerank', color: '#3b82f6' },
  { type: 'answer', label: 'Grounded Answer', color: '#10b981' },
] as const;

export default function KnowledgeGraph({ className = '', interactive = true }: KnowledgeGraphProps) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    let animationFrameId: number;
    let width = (canvas.width = canvas.parentElement?.clientWidth || 600);
    let height = (canvas.height = canvas.parentElement?.clientHeight || 450);

    const handleResize = () => {
      if (!canvas.parentElement) return;
      width = canvas.width = canvas.parentElement.clientWidth;
      height = canvas.height = canvas.parentElement.clientHeight;
    };
    window.addEventListener('resize', handleResize);

    // Mouse coordinates for gentle proximity attraction/repulsion
    const mouse = { x: -1000, y: -1000, active: false };
    const handleMouseMove = (e: MouseEvent) => {
      const rect = canvas.getBoundingClientRect();
      mouse.x = e.clientX - rect.left;
      mouse.y = e.clientY - rect.top;
      mouse.active = true;
    };
    const handleMouseLeave = () => {
      mouse.active = false;
    };

    if (interactive) {
      canvas.addEventListener('mousemove', handleMouseMove);
      canvas.addEventListener('mouseleave', handleMouseLeave);
    }

    // Initialize 28 nodes
    const nodes: Node[] = Array.from({ length: 26 }, (_, i) => {
      const conf = NODE_TYPES[i % NODE_TYPES.length];
      return {
        x: Math.random() * (width - 60) + 30,
        y: Math.random() * (height - 60) + 30,
        vx: (Math.random() - 0.5) * 0.7,
        vy: (Math.random() - 0.5) * 0.7,
        radius: conf.type === 'doc' || conf.type === 'video' ? 5.5 : 4,
        label: conf.label,
        type: conf.type,
        color: conf.color,
      };
    });

    const render = () => {
      ctx.clearRect(0, 0, width, height);

      // Draw subtle connecting links
      for (let i = 0; i < nodes.length; i++) {
        for (let j = i + 1; j < nodes.length; j++) {
          const dx = nodes[i].x - nodes[j].x;
          const dy = nodes[i].y - nodes[j].y;
          const dist = Math.sqrt(dx * dx + dy * dy);

          if (dist < 130) {
            const alpha = (1 - dist / 130) * 0.22;
            ctx.beginPath();
            ctx.strokeStyle = `rgba(139, 92, 246, ${alpha})`;
            ctx.lineWidth = 1;
            ctx.moveTo(nodes[i].x, nodes[i].y);
            ctx.lineTo(nodes[j].x, nodes[j].y);
            ctx.stroke();
          }
        }
      }

      // Update and draw nodes
      nodes.forEach((node) => {
        // Natural movement
        node.x += node.vx;
        node.y += node.vy;

        // Bounce from canvas edges
        if (node.x <= node.radius || node.x >= width - node.radius) node.vx *= -1;
        if (node.y <= node.radius || node.y >= height - node.radius) node.vy *= -1;

        // Mouse interaction
        if (interactive && mouse.active) {
          const mdx = node.x - mouse.x;
          const mdy = node.y - mouse.y;
          const mDist = Math.sqrt(mdx * mdx + mdy * mdy);
          if (mDist < 100 && mDist > 0) {
            const force = (100 - mDist) / 100 * 0.9;
            node.x += (mdx / mDist) * force;
            node.y += (mdy / mDist) * force;
          }
        }

        // Outer glow circle
        ctx.beginPath();
        ctx.arc(node.x, node.y, node.radius * 2.2, 0, Math.PI * 2);
        ctx.fillStyle = `${node.color}15`;
        ctx.fill();

        // Core node circle
        ctx.beginPath();
        ctx.arc(node.x, node.y, node.radius, 0, Math.PI * 2);
        ctx.fillStyle = node.color;
        ctx.shadowColor = node.color;
        ctx.shadowBlur = 8;
        ctx.fill();
        ctx.shadowBlur = 0;
      });

      animationFrameId = requestAnimationFrame(render);
    };

    render();

    return () => {
      cancelAnimationFrame(animationFrameId);
      window.removeEventListener('resize', handleResize);
      if (interactive) {
        canvas.removeEventListener('mousemove', handleMouseMove);
        canvas.removeEventListener('mouseleave', handleMouseLeave);
      }
    };
  }, [interactive]);

  return (
    <div className={`relative w-full h-full overflow-hidden ${className}`}>
      <canvas ref={canvasRef} className="w-full h-full block" />
    </div>
  );
}
