import React, { useState, useRef, useEffect } from 'react';
import { useAuth } from '../contexts/AuthContext';
import './Auth.css';

const Login = ({ onSwitchToRegister }) => {
  const [formData, setFormData] = useState({
    username: '',
    password: '',
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [showForgotPassword, setShowForgotPassword] = useState(false);
  const [forgotPasswordEmail, setForgotPasswordEmail] = useState('');
  const [resetEmailSent, setResetEmailSent] = useState(false);
  const [forgotPasswordLoading, setForgotPasswordLoading] = useState(false);
  const [forgotPasswordError, setForgotPasswordError] = useState('');
  const [loginAttempted, setLoginAttempted] = useState(false);

  const { login, requestPasswordReset } = useAuth();
  const emailInputRef = useRef(null);

  const handleChange = (e) => {
    setFormData({
      ...formData,
      [e.target.name]: e.target.value,
    });
    // Clear error when user starts typing
    if (error) setError('');
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');
    setLoginAttempted(true);

    const result = await login(formData.username, formData.password);

    if (!result.success) {
      setError(result.error);
    }

    setLoading(false);
  };

  const handleForgotPasswordSubmit = async (e) => {
    e.preventDefault();
    setForgotPasswordLoading(true);
    setForgotPasswordError('');

    const result = await requestPasswordReset(forgotPasswordEmail);

    if (result.success) {
      setResetEmailSent(true);
    } else {
      setForgotPasswordError(result.error);
    }

    setForgotPasswordLoading(false);
  };

  const handleShowForgotPassword = () => {
    setShowForgotPassword(true);
    setForgotPasswordError('');
    setResetEmailSent(false);
  };

  const handleBackToLogin = () => {
    setShowForgotPassword(false);
    setForgotPasswordEmail('');
    setForgotPasswordError('');
    setResetEmailSent(false);
  };

  // Auto-focus email input when forgot password form appears
  useEffect(() => {
    if (showForgotPassword && emailInputRef.current) {
      emailInputRef.current.focus();
    }
  }, [showForgotPassword]);

  return (
    <div className="auth-container">
      {/* Tech particles */}
      <div className="tech-particle"></div>
      <div className="tech-particle"></div>
      <div className="tech-particle"></div>
      <div className="tech-particle"></div>

      <div className="auth-card compact">
        <div className="auth-header">
          <h2>{showForgotPassword ? 'Reset Password' : 'Welcome Back'}</h2>
          <p>
            {showForgotPassword
              ? 'Enter your email to receive a password reset link'
              : 'Sign in to your Smart Sales account'
            }
          </p>
        </div>

        {/* Login Form */}
        {!showForgotPassword && (
          <>
            <form onSubmit={handleSubmit} className="auth-form">
              {error && (
                <div className="error-message">
                  <span className="error-icon">⚠</span>
                  {error}
                </div>
              )}

              <div className="form-group">
                <label htmlFor="username">Username</label>
                <input
                  type="text"
                  id="username"
                  name="username"
                  value={formData.username}
                  onChange={handleChange}
                  required
                  placeholder="Enter your username"
                  disabled={loading}
                />
              </div>

              <div className="form-group">
                <label htmlFor="password">Password</label>
                <input
                  type="password"
                  id="password"
                  name="password"
                  value={formData.password}
                  onChange={handleChange}
                  required
                  placeholder="Enter your password"
                  disabled={loading}
                />
              </div>

              <button
                type="submit"
                className="auth-button"
                disabled={loading}
              >
                {loading ? (
                  <>
                    <span className="loading-spinner"></span>
                    Signing In...
                  </>
                ) : (
                  'Sign In'
                )}
              </button>
            </form>

            {/* Show forgot password link only after failed login attempt */}
            {loginAttempted && error && (
              <div className="forgot-password-section">
                <button
                  type="button"
                  className="forgot-password-link"
                  onClick={handleShowForgotPassword}
                  disabled={loading}
                >
                  Forgot your password?
                </button>
              </div>
            )}

            <div className="auth-footer">
              <p>
                Don't have an account?{' '}
                <button
                  type="button"
                  className="link-button"
                  onClick={onSwitchToRegister}
                  disabled={loading}
                >
                  Sign up here
                </button>
              </p>
            </div>
          </>
        )}

        {/* Forgot Password Form */}
        {showForgotPassword && (
          <>
            {forgotPasswordError && (
              <div className="error-message">
                <span className="error-icon">⚠</span>
                {forgotPasswordError}
              </div>
            )}

            {resetEmailSent ? (
              <div className="success-message">
                <span className="success-icon">✅</span>
                <div>
                  <strong>Reset link sent!</strong>
                  <p>Check your email for a password reset link. If you don't see it, check your spam folder.</p>
                </div>
              </div>
            ) : (
              <form onSubmit={handleForgotPasswordSubmit} className="auth-form">
                <div className="form-group">
                  <label htmlFor="reset-email">Email Address</label>
                  <input
                    ref={emailInputRef}
                    type="email"
                    id="reset-email"
                    value={forgotPasswordEmail}
                    onChange={(e) => setForgotPasswordEmail(e.target.value)}
                    required
                    disabled={forgotPasswordLoading}
                    placeholder="Enter your email address"
                  />
                </div>

                <button
                  type="submit"
                  className="auth-button"
                  disabled={forgotPasswordLoading}
                >
                  {forgotPasswordLoading ? (
                    <>
                      <span className="loading-spinner"></span>
                      Sending Reset Link...
                    </>
                  ) : (
                    'Send Reset Link'
                  )}
                </button>
              </form>
            )}

            <div className="auth-footer">
              <button
                type="button"
                className="link-button"
                onClick={handleBackToLogin}
                disabled={forgotPasswordLoading}
              >
                ← Back to Sign In
              </button>
            </div>
          </>
        )}
      </div>
    </div>
  );
};

export default Login;
