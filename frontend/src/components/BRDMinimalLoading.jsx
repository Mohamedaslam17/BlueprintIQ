import React from 'react';

export const BRD_ANALYSIS_STAGES = [
  "INGESTING BRD...",
  "UNDERSTANDING BUSINESS CONTEXT...",
  "IDENTIFYING REQUIREMENTS...",
  "ANALYZING BUSINESS RULES...",
  "EXTRACTING DATA REQUIREMENTS...",
  "CHECKING REQUIREMENT CONSISTENCY...",
  "IDENTIFYING GAPS AND AMBIGUITIES...",
  "BUILDING VALIDATED BUSINESS CONTEXT...",
  "FINALIZING ANALYSIS...",
  "ANALYSIS COMPLETE"
];

export const STAGE_TELEMETRY = [
  "[BRD_INGEST] Ingesting complete document artifact for full-context assessment...",
  "[BIZ_CONTEXT] Evaluating business problem, objectives, processes & scope...",
  "[REQ_IDENT] Identifying requirements, functional expectations & use cases...",
  "[BIZ_RULES] Analyzing business rules, operational logic & conditions...",
  "[DATA_NEEDS] Extracting core business entities, data requirements & attributes...",
  "[CONSISTENCY] Checking requirement consistency, scope alignment & relationships...",
  "[GAP_DETECT] Classifying evidence for ambiguity, contradictions & missing data...",
  "[CTX_SYNTHESIS] Constructing Final Validated Business Context...",
  "[FINAL_REVIEW] Verifying assessment criteria, traceability & downstream readiness...",
  "[COMPLETED] Business Analysis assessment completed with full traceability."
];

export default function BRDMinimalLoading({
  fileName = 'BRD.docx',
  fileSize = null,
  stageIndex = 0,
  isComplete = false
}) {
  const progressPercent = Math.round(((stageIndex + 1) / BRD_ANALYSIS_STAGES.length) * 100);
  const currentStage = BRD_ANALYSIS_STAGES[stageIndex] || BRD_ANALYSIS_STAGES[0];
  const currentLog = STAGE_TELEMETRY[stageIndex] || STAGE_TELEMETRY[0];

  return (
    <div style={{
      position: 'fixed',
      top: 0,
      left: 0,
      right: 0,
      bottom: 0,
      background: 'radial-gradient(ellipse at center, #061324 0%, #000000 80%)',
      zIndex: 9999,
      display: 'flex',
      flexDirection: 'column',
      alignItems: 'center',
      justifyContent: 'center',
      padding: '2rem',
      userSelect: 'none',
      animation: 'fadeIn 0.3s ease'
    }}>
      <style>{`
        @keyframes fadeIn {
          from { opacity: 0; transform: scale(0.98); }
          to { opacity: 1; transform: scale(1); }
        }
        @keyframes spinRing {
          0% { transform: rotate(0deg); }
          100% { transform: rotate(360deg); }
        }
        @keyframes spinRingReverse {
          0% { transform: rotate(360deg); }
          100% { transform: rotate(0deg); }
        }
        @keyframes laserScan {
          0% { top: 12%; opacity: 0.2; }
          50% { top: 80%; opacity: 1; }
          100% { top: 12%; opacity: 0.2; }
        }
        @keyframes pulseGlow {
          0%, 100% { opacity: 0.4; transform: scale(0.95); }
          50% { opacity: 0.8; transform: scale(1.05); }
        }
        @keyframes dotPulse {
          0%, 100% { opacity: 1; transform: scale(1); }
          50% { opacity: 0.4; transform: scale(0.8); }
        }
      `}</style>

      {/* Top Engine Badge */}
      <div style={{
        display: 'flex',
        alignItems: 'center',
        gap: '8px',
        background: 'rgba(0, 240, 255, 0.05)',
        border: '1px solid rgba(0, 240, 255, 0.2)',
        borderRadius: '20px',
        padding: '6px 16px',
        marginBottom: '2.5rem'
      }}>
        <div style={{
          width: '7px',
          height: '7px',
          borderRadius: '50%',
          background: isComplete ? '#00ff88' : '#00f0ff',
          boxShadow: `0 0 8px ${isComplete ? '#00ff88' : '#00f0ff'}`,
          animation: 'dotPulse 1.5s infinite ease-in-out'
        }} />
        <span style={{
          fontSize: '11px',
          fontWeight: '700',
          letterSpacing: '2px',
          color: isComplete ? '#00ff88' : '#00f0ff',
          textTransform: 'uppercase'
        }}>
          BlueprintIQ Intelligence Engine
        </span>
      </div>

      {/* Central Minimal Scanner Graphic */}
      <div style={{
        position: 'relative',
        width: '160px',
        height: '160px',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        marginBottom: '2.5rem'
      }}>
        {/* Ambient background glow */}
        <div style={{
          position: 'absolute',
          width: '180px',
          height: '180px',
          borderRadius: '50%',
          background: isComplete 
            ? 'radial-gradient(circle, rgba(0,255,136,0.15) 0%, transparent 70%)' 
            : 'radial-gradient(circle, rgba(0,240,255,0.15) 0%, transparent 70%)',
          animation: 'pulseGlow 2.5s infinite ease-in-out',
          pointerEvents: 'none'
        }} />

        {/* Outer Rotating Segmented Ring */}
        <div style={{
          position: 'absolute',
          width: '150px',
          height: '150px',
          borderRadius: '50%',
          border: `2px dashed ${isComplete ? 'rgba(0, 255, 136, 0.4)' : 'rgba(0, 240, 255, 0.35)'}`,
          animation: 'spinRing 12s linear infinite'
        }} />

        {/* Inner Counter-Rotating Ring */}
        <div style={{
          position: 'absolute',
          width: '120px',
          height: '120px',
          borderRadius: '50%',
          border: `1.5px solid transparent`,
          borderTopColor: isComplete ? '#00ff88' : '#00f0ff',
          borderRightColor: isComplete ? '#00ff88' : '#00f0ff',
          animation: 'spinRingReverse 4s linear infinite',
          filter: `drop-shadow(0 0 6px ${isComplete ? 'rgba(0,255,136,0.6)' : 'rgba(0,240,255,0.6)'})`
        }} />

        {/* Center Minimal Document Icon Container */}
        <div style={{
          position: 'relative',
          width: '64px',
          height: '76px',
          background: 'rgba(8, 22, 44, 0.85)',
          border: `1.5px solid ${isComplete ? '#00ff88' : 'rgba(0, 240, 255, 0.6)'}`,
          borderRadius: '8px',
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          justifyContent: 'center',
          gap: '5px',
          boxShadow: isComplete 
            ? '0 0 20px rgba(0, 255, 136, 0.3)' 
            : '0 0 20px rgba(0, 240, 255, 0.25)',
          overflow: 'hidden'
        }}>
          {/* Laser Scanning Line */}
          {!isComplete && (
            <div style={{
              position: 'absolute',
              left: 0,
              right: 0,
              height: '2px',
              background: '#00f0ff',
              boxShadow: '0 0 8px #00f0ff, 0 0 14px #00f0ff',
              animation: 'laserScan 2s ease-in-out infinite'
            }} />
          )}

          {isComplete ? (
            <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="#00ff88" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
              <polyline points="20 6 9 17 4 12" />
            </svg>
          ) : (
            <>
              {/* Document Text Line Visuals */}
              <div style={{ width: '32px', height: '3px', background: 'var(--cyan-primary)', borderRadius: '2px', opacity: 0.9 }} />
              <div style={{ width: '38px', height: '2px', background: 'rgba(255,255,255,0.5)', borderRadius: '2px' }} />
              <div style={{ width: '30px', height: '2px', background: 'rgba(255,255,255,0.3)', borderRadius: '2px' }} />
              <div style={{ width: '36px', height: '2px', background: 'rgba(0, 240, 255, 0.4)', borderRadius: '2px' }} />
            </>
          )}
        </div>
      </div>

      {/* Main Status & Progress Panel */}
      <div style={{
        width: '100%',
        maxWidth: '440px',
        textAlign: 'center',
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        gap: '14px'
      }}>
        {/* Phase Step Tag */}
        <div style={{
          fontSize: '11px',
          fontWeight: '700',
          letterSpacing: '2px',
          color: isComplete ? '#00ff88' : 'var(--cyan-primary)',
          textTransform: 'uppercase'
        }}>
          STAGE {String(stageIndex + 1).padStart(2, '0')} / {String(BRD_ANALYSIS_STAGES.length).padStart(2, '0')}
        </div>

        {/* Live Stage Name */}
        <div style={{
          fontSize: '1.25rem',
          fontWeight: '800',
          color: '#ffffff',
          letterSpacing: '1.5px',
          textTransform: 'uppercase',
          textShadow: isComplete 
            ? '0 0 16px rgba(0, 255, 136, 0.8)' 
            : '0 0 14px rgba(0, 240, 255, 0.6)',
          minHeight: '28px',
          transition: 'all 0.2s ease'
        }}>
          {currentStage}
        </div>

        {/* Minimal Progress Bar */}
        <div style={{
          width: '100%',
          display: 'flex',
          alignItems: 'center',
          gap: '14px',
          marginTop: '4px'
        }}>
          <div style={{
            flex: 1,
            height: '4px',
            background: 'rgba(255, 255, 255, 0.08)',
            borderRadius: '2px',
            overflow: 'hidden',
            position: 'relative'
          }}>
            <div style={{
              width: `${progressPercent}%`,
              height: '100%',
              background: isComplete 
                ? 'linear-gradient(90deg, #00f0ff 0%, #00ff88 100%)' 
                : 'linear-gradient(90deg, #0077ff 0%, #00f0ff 100%)',
              boxShadow: isComplete 
                ? '0 0 12px rgba(0, 255, 136, 0.9)' 
                : '0 0 10px rgba(0, 240, 255, 0.8)',
              transition: 'width 0.35s ease-out'
            }} />
          </div>
          <span style={{
            fontSize: '12px',
            fontWeight: '800',
            color: isComplete ? '#00ff88' : 'var(--cyan-primary)',
            letterSpacing: '1px',
            minWidth: '36px',
            textAlign: 'right'
          }}>
            {progressPercent}%
          </span>
        </div>

        {/* Real-time Telemetry Line */}
        <div style={{
          fontSize: '11px',
          color: 'var(--text-secondary)',
          fontFamily: 'monospace',
          minHeight: '18px',
          opacity: 0.85
        }}>
          {currentLog}
        </div>

        {/* File Target Pill */}
        <div style={{
          marginTop: '1.5rem',
          background: 'rgba(0, 0, 0, 0.35)',
          border: '1px solid rgba(255, 255, 255, 0.08)',
          borderRadius: '6px',
          padding: '6px 14px',
          fontSize: '11px',
          color: 'var(--text-secondary)',
          display: 'flex',
          alignItems: 'center',
          gap: '8px'
        }}>
          <span style={{ color: '#fff', fontWeight: '600' }}>{fileName}</span>
          {fileSize && (
            <span>• {(fileSize / (1024 * 1024)).toFixed(2)} MB</span>
          )}
          <span style={{ color: isComplete ? '#00ff88' : 'var(--cyan-primary)' }}>
            • {isComplete ? 'READY' : 'PROCESSING'}
          </span>
        </div>
      </div>
    </div>
  );
}
