import React from 'react';
import { Link } from 'react-router-dom';

export default function Projects() {
  return (
    <div style={{ padding: '2rem', height: '100%', display: 'flex', flexDirection: 'column' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '2rem' }}>
        <div>
          <h1 style={{ fontSize: '1.5rem', marginBottom: '0.5rem' }}>My Projects</h1>
          <p style={{ color: 'var(--text-secondary)' }}>Create and manage your data engineering projects</p>
        </div>
        <button className="glass-panel" style={{ padding: '10px 20px', color: 'var(--cyan-primary)', border: '1px solid var(--cyan-primary)', cursor: 'pointer', background: 'rgba(0, 240, 255, 0.05)', borderRadius: '6px' }}>
          + New Project
        </button>
      </div>
      
      <div style={{ display: 'flex', gap: '20px', flexWrap: 'wrap' }}>
        <Link to="/projects/1" style={{ textDecoration: 'none' }}>
          <div className="glass-panel" style={{ width: '300px', padding: '20px', cursor: 'pointer', transition: 'all 0.2s ease' }}>
            <h3 style={{ color: 'white', marginBottom: '10px' }}>Star Air Revenue Platform</h3>
            <span style={{ fontSize: '12px', background: 'rgba(255,255,255,0.1)', padding: '4px 8px', borderRadius: '4px', color: '#ccc' }}>DRAFT</span>
            <div style={{ marginTop: '20px', height: '4px', background: 'rgba(255,255,255,0.1)', borderRadius: '2px', overflow: 'hidden' }}>
              <div style={{ width: '25%', height: '100%', background: 'var(--cyan-primary)' }}></div>
            </div>
            <p style={{ color: 'var(--text-secondary)', fontSize: '12px', marginTop: '10px' }}>25% Completed</p>
          </div>
        </Link>
      </div>
    </div>
  );
}
