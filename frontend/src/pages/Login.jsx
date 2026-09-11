import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { BrainCircuit, Mail, Lock, Eye, EyeOff, ArrowRight, AlertCircle, Loader2, Check } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import LoginScene from '../three/LoginScene';
import './Login.css';

export default function Login() {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [rememberMe, setRememberMe] = useState(true);
  const [showPassword, setShowPassword] = useState(false);
  const [errorMessage, setErrorMessage] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);

  const { login } = useAuth();
  const navigate = useNavigate();

  const handleSubmit = async (e) => {
    if (e) e.preventDefault();
    setErrorMessage('');

    if (!email.trim() || !password.trim()) {
      setErrorMessage('Please enter both your email/username and password.');
      return;
    }

    setIsSubmitting(true);
    try {
      const result = await login(email, password, rememberMe);
      if (result.success) {
        navigate('/', { replace: true });
      } else {
        setErrorMessage(result.error || 'Authentication failed. Please try again.');
      }
    } catch {
      setErrorMessage('An unexpected error occurred. Please try again.');
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleQuickDemoFill = () => {
    setEmail('blueprintiqadmin');
    setPassword('blueprintiqadmin');
    setErrorMessage('');
  };

  return (
    <div className="login-container">
      {/* 3D Interactive WebGL Scene */}
      <LoginScene />

      {/* Foreground UI Layer */}
      <div className="login-ui-overlay">
        
        {/* Top Navigation / Brand Bar */}
        <header className="login-header">
          <div className="login-brand-logo">
            <BrainCircuit className="brand-icon" size={32} />
            <div className="brand-text">
              <span className="brand-name">BLUEPRINTIQ</span>
              <span className="brand-tagline">PRE-DEVELOPMENT INTELLIGENCE</span>
            </div>
          </div>

          <div className="header-badge-phrase">
            <span className="phrase-text">TURN INSIGHTS INTO BETTER DATA SOLUTIONS</span>
            <div className="accent-line-green" />
          </div>
        </header>

        {/* Main Hero & Login Content */}
        <main className="login-main-content">
          
          {/* Left Column: Bold Hero Typography */}
          <section className="login-hero-left">
            <h1 className="hero-headline">
              <span>PLAN</span>
              <span>VALIDATE</span>
              <span>BUILD</span>
              <span className="cyan-highlight">WITH CONFIDENCE</span>
            </h1>
            <div className="cyan-accent-bar" />
            <p className="hero-subtext">
              Intelligence-driven assessments for successful data projects.
            </p>
          </section>

          {/* Center Column: Glassmorphic Login Panel */}
          <section className="login-panel-center">
            <div className="glass-login-card">
              
              {/* Card Header Icon & Branding */}
              <div className="card-top-branding">
                <div className="card-icon-wrapper">
                  <BrainCircuit className="card-brand-icon" size={36} />
                </div>
                <h2 className="card-brand-title">BLUEPRINTIQ</h2>
                <span className="card-brand-subtitle">PRE-DEVELOPMENT INTELLIGENCE</span>
              </div>

              {/* Welcome Titles */}
              <div className="card-welcome-header">
                <h3 className="welcome-title">Welcome Back</h3>
                <p className="welcome-subtitle">Sign in to continue to BlueprintIQ</p>
              </div>

              {/* Error Message Banner */}
              {errorMessage && (
                <div className="login-error-banner" role="alert">
                  <AlertCircle size={16} className="error-icon" />
                  <span>{errorMessage}</span>
                </div>
              )}

              {/* Login Form */}
              <form onSubmit={handleSubmit} className="login-form" noValidate>
                
                {/* Email / Username Field */}
                <div className="form-group">
                  <label htmlFor="email" className="form-label">Username / Email</label>
                  <div className="input-wrapper">
                    <Mail className="input-icon" size={18} />
                    <input
                      id="email"
                      type="text"
                      className="form-input"
                      placeholder="Enter username or email"
                      value={email}
                      onChange={(e) => setEmail(e.target.value)}
                      disabled={isSubmitting}
                      autoComplete="username"
                      required
                    />
                  </div>
                </div>

                {/* Password Field */}
                <div className="form-group">
                  <label htmlFor="password" className="form-label">Password</label>
                  <div className="input-wrapper">
                    <Lock className="input-icon" size={18} />
                    <input
                      id="password"
                      type={showPassword ? 'text' : 'password'}
                      className="form-input has-toggle"
                      placeholder="Enter your password"
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                      disabled={isSubmitting}
                      autoComplete="current-password"
                      required
                    />
                    <button
                      type="button"
                      className="password-toggle-btn"
                      onClick={() => setShowPassword(!showPassword)}
                      tabIndex={-1}
                      aria-label={showPassword ? 'Hide password' : 'Show password'}
                    >
                      {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
                    </button>
                  </div>
                </div>

                {/* Form Controls: Remember Me & Forgot Password */}
                <div className="form-controls-row">
                  <label className="checkbox-container">
                    <input
                      type="checkbox"
                      checked={rememberMe}
                      onChange={(e) => setRememberMe(e.target.checked)}
                      disabled={isSubmitting}
                    />
                    <span className="custom-checkbox">
                      {rememberMe && <Check size={11} strokeWidth={4} color="#030712" />}
                    </span>
                    <span className="checkbox-label">Remember me</span>
                  </label>

                  <button
                    type="button"
                    className="forgot-password-link"
                    onClick={handleQuickDemoFill}
                    title="Click to auto-fill demo credentials"
                  >
                    Forgot password?
                  </button>
                </div>

                {/* Submit Button */}
                <button
                  type="submit"
                  className={`btn-sign-in ${isSubmitting ? 'submitting' : ''}`}
                  disabled={isSubmitting}
                >
                  {isSubmitting ? (
                    <>
                      <Loader2 size={18} className="btn-spinner" />
                      <span>AUTHENTICATING...</span>
                    </>
                  ) : (
                    <>
                      <span>SIGN IN</span>
                      <ArrowRight size={18} className="btn-arrow" />
                    </>
                  )}
                </button>
              </form>

              {/* Bottom Card Footer Tag */}
              <div className="card-bottom-tag">
                <div className="tag-line" />
                <span className="tag-text">DATA INTELLIGENCE ENGINE</span>
                <div className="tag-line" />
              </div>

            </div>
          </section>

          {/* Right Column: Kept visually open so the 3D Sphere shines through */}
          <section className="login-hero-right" aria-hidden="true" />

        </main>

        {/* Bottom Footer Bar */}
        <footer className="login-footer">
          <div className="footer-left">
            <span>&copy; 2026 BlueprintIQ. All rights reserved.</span>
          </div>

          <div className="footer-right">
            <span className="footer-slogan">INTELLIGENCE TODAY. BETTER TOMORROW.</span>
            <div className="accent-line-emerald" />
          </div>
        </footer>

      </div>
    </div>
  );
}
