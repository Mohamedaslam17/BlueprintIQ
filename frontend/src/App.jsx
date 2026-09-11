import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import ProtectedRoute from './components/ProtectedRoute';
import Layout from './components/Layout';
import Login from './pages/Login';
import Overview from './pages/Overview';
import MyProjects from './pages/MyProjects';
import ProjectWorkspace from './pages/ProjectWorkspace';

import BusinessAnalysis from './pages/BusinessAnalysis';
import DataModelingReview from './pages/DataModelingReview';
import MappingValidation from './pages/MappingValidation';
import ProjectReadiness from './pages/ProjectReadiness';

function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          {/* Public Authentication Gateway */}
          <Route path="/login" element={<Login />} />

          {/* Protected Application Routes */}
          <Route element={<ProtectedRoute />}>
            <Route path="/" element={<Layout />}>
              <Route index element={<Overview />} />
              <Route path="projects" element={<MyProjects />} />
              <Route path="projects/:id" element={<ProjectWorkspace />} />
              <Route path="projects/:id/business-analysis" element={<BusinessAnalysis />} />
              <Route path="projects/:id/data-modeling" element={<DataModelingReview />} />
              <Route path="projects/:id/mapping-validation" element={<MappingValidation />} />
              <Route path="projects/:id/readiness" element={<ProjectReadiness />} />
            </Route>
          </Route>

          {/* Catch-all Redirect */}
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}

export default App;
