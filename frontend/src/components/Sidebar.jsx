import { NavLink, useLocation } from 'react-router-dom';
import { Home, Folder, BarChart, Database, Network, ShieldCheck, Settings, BrainCircuit } from 'lucide-react';
import './Sidebar.css';

export default function Sidebar() {
  const location = useLocation();
  
  // Extract projectId if we are inside a project route
  const pathParts = location.pathname.split('/');
  const isProjectView = pathParts[1] === 'projects' && pathParts[2];
  const projectId = isProjectView ? pathParts[2] : null;

  return (
    <div className="sidebar">
      <div className="sidebar-header">
        <div className="logo-container">
          <BrainCircuit className="logo-icon" size={28} />
          <div className="logo-text">
            <h2>BLUEPRINTIQ</h2>
            <span>Pre-Development Intelligence</span>
          </div>
        </div>
      </div>

      <nav className="sidebar-nav">
        <div className="nav-section">
          <NavLink to="/" className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`} end>
            <Home size={18} />
            <span>Overview</span>
          </NavLink>
          <NavLink to="/projects" className={({ isActive }) => `nav-item ${isActive && !isProjectView ? 'active' : ''}`} end>
            <Folder size={18} />
            <span>My Projects</span>
          </NavLink>
        </div>

        <div className="nav-section">
          <div className="nav-section-title">PROJECT REVIEWS</div>
          
          {/* If a project is selected, link to its review modules. If not, render as disabled text. */}
          {projectId ? (
            <>
              <NavLink to={`/projects/${projectId}/business-analysis`} className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
                <BarChart size={18} />
                <span>Business Analysis</span>
              </NavLink>
              <NavLink to={`/projects/${projectId}/data-modeling`} className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
                <Database size={18} />
                <span>Data Modeling Review</span>
              </NavLink>
              <NavLink to={`/projects/${projectId}/mapping-validation`} className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
                <Network size={18} />
                <span>Mapping Validation</span>
              </NavLink>
              <NavLink to={`/projects/${projectId}/readiness`} className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
                <ShieldCheck size={18} />
                <span>Project Readiness</span>
              </NavLink>
            </>
          ) : (
            <>
              <div className="nav-item disabled" style={{ opacity: 0.5, cursor: 'not-allowed' }}>
                <BarChart size={18} />
                <span>Business Analysis</span>
              </div>
              <div className="nav-item disabled" style={{ opacity: 0.5, cursor: 'not-allowed' }}>
                <Database size={18} />
                <span>Data Modeling Review</span>
              </div>
              <div className="nav-item disabled" style={{ opacity: 0.5, cursor: 'not-allowed' }}>
                <Network size={18} />
                <span>Mapping Validation</span>
              </div>
              <div className="nav-item disabled" style={{ opacity: 0.5, cursor: 'not-allowed' }}>
                <ShieldCheck size={18} />
                <span>Project Readiness</span>
              </div>
            </>
          )}
        </div>
      </nav>

      <div className="sidebar-footer">
        <NavLink to="/settings" className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
          <Settings size={18} />
          <span>Settings</span>
        </NavLink>
      </div>
    </div>
  );
}
