import React, { useState, useEffect } from 'react';
import './WorkspaceLoader.css';

/**
 * WorkspaceLoader
 * 
 * Minimal, high-tech BlueprintIQ micro-indicator for initializing/connecting
 * project workspaces without heavy WebGL overhead or full-screen interruptions.
 */
export default function WorkspaceLoader({ label = 'INITIALIZING PROJECT', minHeight = '420px' }) {
  const [dots, setDots] = useState('');

  useEffect(() => {
    const interval = setInterval(() => {
      setDots((prev) => (prev.length >= 3 ? '' : prev + '.'));
    }, 450);
    return () => clearInterval(interval);
  }, []);

  return (
    <div 
      className="workspace-loader-container" 
      style={{ minHeight }}
      role="status" 
      aria-live="polite"
      aria-label={`${label}...`}
    >
      <div className="workspace-loader-graphics">
        <svg 
          className="workspace-loader-svg" 
          viewBox="0 0 52 52" 
          fill="none" 
          xmlns="http://www.w3.org/2000/svg"
        >
          {/* Subtle Ambient Background Ring Track */}
          <circle 
            cx="26" 
            cy="26" 
            r="22" 
            stroke="rgba(0, 240, 255, 0.1)" 
            strokeWidth="1" 
          />

          {/* Outer Ring with Arc & Orbital Photon */}
          <g className="loader-ring-outer">
            <circle 
              cx="26" 
              cy="26" 
              r="22" 
              stroke="url(#outerRingGrad)" 
              strokeWidth="1.4" 
              strokeDasharray="28 20" 
              strokeLinecap="round" 
            />
            {/* Small glowing photon on outer orbit */}
            <circle 
              cx="26" 
              cy="4" 
              r="1.8" 
              fill="#ffffff" 
              className="loader-photon" 
            />
          </g>

          {/* Inner Counter-Rotating Ring */}
          <g className="loader-ring-inner">
            <circle 
              cx="26" 
              cy="26" 
              r="13" 
              stroke="rgba(0, 240, 255, 0.45)" 
              strokeWidth="1.2" 
              strokeDasharray="16 10" 
              strokeLinecap="round" 
            />
            <circle 
              cx="26" 
              cy="26" 
              r="13" 
              stroke="rgba(0, 255, 136, 0.55)" 
              strokeWidth="1.2" 
              strokeDasharray="5 22" 
              strokeDashoffset="7" 
            />
          </g>

          {/* Glowing Central Breathing Core */}
          <circle 
            cx="26" 
            cy="26" 
            r="3.5" 
            className="loader-core-dot" 
          />

          {/* Gradients */}
          <defs>
            <linearGradient id="outerRingGrad" x1="0%" y1="0%" x2="100%" y2="100%">
              <stop offset="0%" stopColor="#00f0ff" stopOpacity="0.9" />
              <stop offset="60%" stopColor="#00a8ff" stopOpacity="0.4" />
              <stop offset="100%" stopColor="#00ff88" stopOpacity="0.1" />
            </linearGradient>
          </defs>
        </svg>
      </div>

      {/* Futuristic Minimal Typography */}
      <div className="workspace-loader-label">
        <span>{label}</span>
        <span className="workspace-loader-dots">{dots}</span>
      </div>
    </div>
  );
}
