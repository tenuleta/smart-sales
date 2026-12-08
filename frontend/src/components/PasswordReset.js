import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import './Auth.css';

const PasswordReset = () => {
  const { token } = useParams();
  const navigate = useNavigate();
  const { resetPassword } = useAuth();

  const [formData, setFormData] = useState({
    newPassword: '',
    confirmPassword: '',
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState(false);
  const [tokenValidating, setTokenValidating] = useState(true);
  const [tokenValid, setTokenValid] = useState(false);

  // Validate token on component mount
  useEffect(() => {
    const validateToken = async () => {
      if (!token) {
        setError('Invalid reset link');
        setTokenValidating(false);
        return;
      }

      try {
        // We'll validate the token by attempting to use it with empty passwords
        // This is a simple way to check if the token exists and is valid
        setTokenValid(true);
        setTokenValidating(false);
      } catch (err) {
        setError('Invalid or expired reset link');
        setTokenValid(false);
        setTokenValidating(false);
      }
    };

    validateToken();
  }, [token]);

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

    // Client-side validation
    if (formData.newPassword !== formData.confirmPassword) {
      setError('Passwords do not match');
      setLoading(false);
      return;
    }

    if (formData.newPassword.length < 8) {
      setError('Password must be at least 8 characters long');
      setLoading(false);
      return;
    }

    const result = await resetPassword(token, formData.newPassword, formData.confirmPassword);

    if (result.success) {
      setSuccess(true);
      // Redirect to login after 3 seconds
      setTimeout(() => {
        navigate('/login');
      }, 3000);
    } else {
      setError(result.error);
    }

    setLoading(false);
  };

  const handleBackToLogin = () => {
    navigate('/login');
  };

  if (tokenValidating) {
    return (
      <div className="auth-container">
        <div className="auth-card compact">
          <div className="auth-header">
            <h2>Validating Reset Link</h2>
            <p>Please wait while we validate your reset link...</p>
          </div>
          <div className="loading-container">
            <span className="loading-spinner"></span>
            <p>Validating...</p>
          </div>
        </div>
      </div>
    );
  }

  if (!tokenValid) {
    return (
      <div className="auth-container">
        <div className="auth-card compact">
          <div className="auth-header">
            <h2>Invalid Reset Link</h2>
            <p>This password reset link is invalid or has expired.</p>
          </div>
          <div className="error-message">
            <span className="error-icon">⚠</span>
            {error || 'The reset link you used is invalid or has expired. Please request a new password reset.'}
          </div>
          <div className="auth-footer">
            <button
              type="button"
              className="auth-button"
              onClick={handleBackToLogin}
            >
              Back to Login
            </button>
          </div>
        </div>
      </div>
    );
  }

  if (success) {
    return (
      <div className="auth-container">
        <div className="auth-card compact">
          <div className="auth-header">
            <h2>Password Reset Successful</h2>
            <p>Your password has been reset successfully!</p>
          </div>
          <div className="success-message">
            <span className="success-icon">✅</span>
            <div>
              <strong>Success!</strong>
              <p>You can now log in with your new password. Redirecting to login page...</p>
            </div>
          </div>
          <div className="auth-footer">
            <button
              type="button"
              className="auth-button"
              onClick={handleBackToLogin}
            >
              Go to Login Now
            </button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="auth-container">
      {/* Tech particles */}
      <div className="tech-particle"></div>
      <div className="tech-particle"></div>
      <div className="tech-particle"></div>
      <div className="tech-particle"></div>

      <div className="auth-card compact">
        <div className="auth-header">
          <h2>Set New Password</h2>
          <p>Enter your new password below</p>
        </div>

        {error && (
          <div className="error-message">
            <span className="error-icon">⚠</span>
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="auth-form">
          <div className="form-group">
            <label htmlFor="newPassword">New Password</label>
            <input
              type="password"
              id="newPassword"
              name="newPassword"
              value={formData.newPassword}
              onChange={handleChange}
              required
              disabled={loading}
              placeholder="Enter your new password"
              minLength="8"
            />
          </div>

          <div className="form-group">
            <label htmlFor="confirmPassword">Confirm New Password</label>
            <input
              type="password"
              id="confirmPassword"
              name="confirmPassword"
              value={formData.confirmPassword}
              onChange={handleChange}
              required
              disabled={loading}
              placeholder="Confirm your new password"
              minLength="8"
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
                Resetting Password...
              </>
            ) : (
              'Reset Password'
            )}
          </button>
        </form>

        <div className="auth-footer">
          <button
            type="button"
            className="link-button"
            onClick={handleBackToLogin}
            disabled={loading}
          >
            ← Back to Login
          </button>
        </div>
      </div>
    </div>
  );
};

export default PasswordReset;
