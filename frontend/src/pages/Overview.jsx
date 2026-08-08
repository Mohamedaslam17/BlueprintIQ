import React from 'react';
import HeroScene from '../three/HeroScene';

export default function Overview() {
  return (
    <div style={{ height: '100%', display: 'flex', flexDirection: 'column', position: 'relative', overflow: 'hidden' }}>
      
      {/* 3D Scene Area (Takes up majority of the screen ~ 75%) */}
      <div style={{ flex: '1 1 75%', position: 'relative' }}>
        
        {/* Floating Header removed as requested */}

        
        <HeroScene />
      </div>

      {/* Information Indicators (Bottom ~25%) */}
      <div style={{ flex: '0 0 auto', padding: '1.5rem 2.5rem 2.5rem', background: 'linear-gradient(to top, var(--bg-deep) 40%, transparent)' }}>
        
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '2rem' }}>
          
          {/* Artifacts */}
          <div className="glass-panel" style={{ padding: '1.5rem', border: '1px solid rgba(0, 240, 255, 0.15)' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '1rem' }}>
              <div style={{ width: '8px', height: '8px', background: 'var(--cyan-primary)', borderRadius: '50%', boxShadow: '0 0 10px var(--cyan-primary)' }}></div>
              <h3 style={{ fontSize: '12px', letterSpacing: '1.5px', color: 'var(--text-secondary)', margin: 0 }}>PROJECT ARTIFACTS</h3>
            </div>
            <p style={{ fontSize: '14px', fontWeight: '500', color: 'white', letterSpacing: '0.5px' }}>
              BRD &bull; SSA &bull; STTM
            </p>
          </div>

          {/* Intelligence */}
          <div className="glass-panel" style={{ padding: '1.5rem', border: '1px solid rgba(0, 255, 136, 0.15)' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '1rem' }}>
              <div style={{ width: '8px', height: '8px', background: 'var(--emerald)', borderRadius: '50%', boxShadow: '0 0 10px var(--emerald)' }}></div>
              <h3 style={{ fontSize: '12px', letterSpacing: '1.5px', color: 'var(--text-secondary)', margin: 0 }}>INTELLIGENCE REVIEWS</h3>
            </div>
            <p style={{ fontSize: '14px', fontWeight: '500', color: 'white', letterSpacing: '0.5px' }}>
              Business &bull; Modeling &bull; Mapping
            </p>
          </div>

          {/* Outcome */}
          <div className="glass-panel" style={{ padding: '1.5rem', border: '1px solid rgba(255, 170, 0, 0.15)' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '1rem' }}>
              <div style={{ width: '8px', height: '8px', background: 'var(--amber)', borderRadius: '50%', boxShadow: '0 0 10px var(--amber)' }}></div>
              <h3 style={{ fontSize: '12px', letterSpacing: '1.5px', color: 'var(--text-secondary)', margin: 0 }}>FINAL OUTCOME</h3>
            </div>
            <p style={{ fontSize: '14px', fontWeight: '500', color: 'white', letterSpacing: '0.5px' }}>
              Project Readiness Report
            </p>
          </div>

        </div>
      </div>

    </div>
  );
}
