import { NavLink, useLocation, useNavigate } from 'react-router-dom';
import { Home, Folder, BarChart, Database, Network, ShieldCheck, BrainCircuit, LogOut } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import './Sidebar.css';

export default function Sidebar() {
  const location = useLocation();
  const navigate = useNavigate();
  const { logout, user } = useAuth();
  
  // Extract projectId if we are inside a project route
  const pathParts = location.pathname.split('/');
  const isProjectView = pathParts[1] === 'projects' && pathParts[2];
  const projectId = isProjectView ? pathParts[2] : null;

  const handleLogout = () => {
    logout();
    navigate('/login', { replace: true });
  };

  return (
    <div className="sidebar">
      <div className="sidebar-header">
        <div className="logo-container" title="BlueprintIQ Pre-Development Intelligence">
          <div className="logo-icon-wrap">
            <BrainCircuit className="logo-icon" size={28} />
          </div>
          <div className="logo-text">
            <h2>BLUEPRINTIQ</h2>
            <div className="logo-subtitle">
              <span>PRE-DEVELOPMENT</span>
              <span>INTELLIGENCE</span>
            </div>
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
              <div 
                className="nav-item disabled" 
                title="Available after a project is selected in My Projects"
              >
                <BarChart size={18} />
                <span>Business Analysis</span>
              </div>
              <div 
                className="nav-item disabled" 
                title="Available after a project is selected in My Projects"
              >
                <Database size={18} />
                <span>Data Modeling Review</span>
              </div>
              <div 
                className="nav-item disabled" 
                title="Available after a project is selected in My Projects"
              >
                <Network size={18} />
                <span>Mapping Validation</span>
              </div>
              <div 
                className="nav-item disabled" 
                title="Available after a project is selected in My Projects"
              >
                <ShieldCheck size={18} />
                <span>Project Readiness</span>
              </div>
            </>
          )}
        </div>
      </nav>

      <div className="sidebar-footer">
        <div 
          className="nav-item settings-btn" 
          onClick={() => alert('BlueprintIQ System Settings & Configuration')}
          title="BlueprintIQ System Settings & Configuration"
        >
          <svg width={18} height={18} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <path d="M12.22 2h-.44a2 2 0 0 0-2 2v.18a2 2 0 0 1-1 1.73l-.43.25a2 2 0 0 1-2 0l-.15-.08a2 2 0 0 0-2.73.73l-.22.38a2 2 0 0 0 .73 2.73l.15.1a2 2 0 0 1 1 1.72v.51a2 2 0 0 1-1 1.74l-.15.09a2 2 0 0 0-.73 2.73l.22.38a2 2 0 0 0 2.73.73l.15-.08a2 2 0 0 1 2 0l.43.25a2 2 0 0 1 1 1.73V20a2 2 0 0 0 2 2h.44a2 2 0 0 0 2-2v-.18a2 2 0 0 1 1-1.73l.43-.25a2 2 0 0 1 2 0l.15.08a2 2 0 0 0 2.73-.73l.22-.39a2 2 0 0 0-.73-2.73l-.15-.08a2 2 0 0 1-1-1.74v-.5a2 2 0 0 1 1-1.74l.15-.09a2 2 0 0 0 .73-2.73l-.22-.38a2 2 0 0 0-2.73-.73l-.15.08a2 2 0 0 1-2 0l-.43-.25a2 2 0 0 1-1-1.73V4a2 2 0 0 0-2-2z" />
            <circle cx="12" cy="12" r="3" />
          </svg>
          <span>Settings</span>
        </div>
        <button 
          type="button"
          onClick={handleLogout}
          className="nav-item logout-btn"
          title={user?.email ? `Signed in as ${user.email}` : 'Sign out'}
        >
          <LogOut size={18} color="#ef4444" />
          <span>Sign Out</span>
        </button>
      </div>
    </div>
  );
}
