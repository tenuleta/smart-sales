import React from 'react';
import { useNavigate } from 'react-router-dom';
import { Shield, ArrowLeft } from 'lucide-react';
import './AccessDenied.css';

const AccessDenied = ({ userRole = 'salesperson' }) => {
  const navigate = useNavigate();

  const handleGoBack = () => {
    navigate('/dashboard');
  };
  return (
    <div className="access-denied-container">
      <div className="access-denied-content">
        <div className="access-denied-icon">
          <Shield size={64} />
        </div>
        
        <h2>Access Restricted</h2>
        
        <p className="access-denied-message">
          Sorry, the forecasting features are only available to managers and administrators.
          As a {userRole}, you don't have permission to access this section.
        </p>
        
        <div className="access-denied-details">
          <h3>Available Features for Your Role:</h3>
          <ul>
            <li>View and manage customers</li>
            <li>Browse product catalog</li>
            <li>Create and manage sales</li>
            <li>View inventory status</li>
            <li>Access dashboard insights</li>
          </ul>
        </div>
        
        <button
          className="go-back-btn"
          onClick={handleGoBack}
        >
          <ArrowLeft size={18} />
          Go Back to Dashboard
        </button>
        
        <p className="contact-admin">
          Need access to forecasting features? Contact your administrator.
        </p>
      </div>
    </div>
  );
};

export default AccessDenied;
