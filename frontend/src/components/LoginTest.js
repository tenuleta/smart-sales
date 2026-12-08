import React, { useState } from 'react';
import axios from 'axios';

const LoginTest = () => {
  const [result, setResult] = useState('');
  const [loading, setLoading] = useState(false);

  const testConnection = async () => {
    setLoading(true);
    setResult('Testing connection...');
    
    try {
      // Test basic connectivity
      const response = await axios.get('http://127.0.0.1:8000/api/', { timeout: 5000 });
      setResult(`✅ Backend reachable. Status: ${response.status}`);
    } catch (error) {
      setResult(`❌ Backend connection failed: ${error.message}`);
    }
    setLoading(false);
  };

  const testLogin = async () => {
    setLoading(true);
    setResult('Testing login...');
    
    try {
      const response = await axios.post('http://127.0.0.1:8000/api/auth/login/', {
        username: 'admin',
        password: 'admin123'
      }, { timeout: 10000 });
      
      if (response.data.success) {
        setResult(`✅ Login successful! User: ${response.data.user.username}`);
      } else {
        setResult(`❌ Login failed: ${response.data.error}`);
      }
    } catch (error) {
      console.error('Login test error:', error);
      setResult(`❌ Login request failed: ${error.response?.data?.error || error.message}`);
    }
    setLoading(false);
  };

  return (
    <div style={{ padding: '20px', fontFamily: 'monospace' }}>
      <h3>🔧 Login Debug Tool</h3>
      
      <div style={{ marginBottom: '20px' }}>
        <button 
          onClick={testConnection} 
          disabled={loading}
          style={{ marginRight: '10px', padding: '10px' }}
        >
          Test Backend Connection
        </button>
        
        <button 
          onClick={testLogin} 
          disabled={loading}
          style={{ padding: '10px' }}
        >
          Test Login (admin/admin123)
        </button>
      </div>
      
      <div style={{ 
        background: '#f5f5f5', 
        padding: '15px', 
        borderRadius: '5px',
        minHeight: '100px',
        whiteSpace: 'pre-wrap'
      }}>
        {loading ? '⏳ Loading...' : result || 'Click a button to test'}
      </div>
      
      <div style={{ marginTop: '20px', fontSize: '12px', color: '#666' }}>
        <p><strong>Frontend URL:</strong> {window.location.origin}</p>
        <p><strong>Backend URL:</strong> http://127.0.0.1:8000</p>
        <p><strong>User Agent:</strong> {navigator.userAgent}</p>
      </div>
    </div>
  );
};

export default LoginTest;
