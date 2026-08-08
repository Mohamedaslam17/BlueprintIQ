import { Outlet } from 'react-router-dom';
import Sidebar from './Sidebar';
import './Layout.css'; // Let's add specific layout CSS

export default function Layout() {
  return (
    <div className="app-layout">
      <Sidebar />
      <main className="main-content">
        <Outlet />
      </main>
    </div>
  );
}
