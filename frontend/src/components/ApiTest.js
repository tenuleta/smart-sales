import React, { useState } from 'react';
import { useAuth } from '../contexts/AuthContext';

const ApiTest = () => {
  const { api, user } = useAuth();
  const [results, setResults] = useState({});
  const [loading, setLoading] = useState(false);

  const testEndpoint = async (name, endpoint) => {
    setLoading(true);
    try {
      const response = await api.get(endpoint);
      setResults(prev => ({
        ...prev,
        [name]: {
          status: 'success',
          data: response.data,
          count: Array.isArray(response.data) ? response.data.length : 'N/A'
        }
      }));
    } catch (error) {
      setResults(prev => ({
        ...prev,
        [name]: {
          status: 'error',
          error: error.response?.data || error.message,
          statusCode: error.response?.status
        }
      }));
    }
    setLoading(false);
  };

  const testForecastDashboard = async () => {
    setLoading(true);
    try {
      // First get a product
      const productsResponse = await api.get('/api/products/');
      const products = productsResponse.data.results || productsResponse.data;

      if (products.length > 0) {
        const productId = products[0].id;
        const response = await api.get(`/api/forecasts/dashboard/${productId}/`);
        setResults(prev => ({
          ...prev,
          'forecast-dashboard': {
            status: 'success',
            data: response.data,
            productName: response.data.product?.name
          }
        }));
      } else {
        setResults(prev => ({
          ...prev,
          'forecast-dashboard': {
            status: 'error',
            error: 'No products available to test with'
          }
        }));
      }
    } catch (error) {
      setResults(prev => ({
        ...prev,
        'forecast-dashboard': {
          status: 'error',
          error: error.response?.data || error.message,
          statusCode: error.response?.status
        }
      }));
    }
    setLoading(false);
  };

  const runAllTests = async () => {
    setResults({});
    await testEndpoint('products', '/api/products/');
    await testEndpoint('forecasts', '/api/forecasts/');
    await testEndpoint('sales', '/api/sales/');
    await testForecastDashboard();
  };

  return (
    <div style={{ padding: '20px', fontFamily: 'monospace' }}>
      <h2>API Communication Test</h2>
      
      <div style={{ marginBottom: '20px' }}>
        <p><strong>User:</strong> {user?.username || 'Not logged in'}</p>
        <p><strong>Role:</strong> {user?.profile?.role_name || 'Unknown'}</p>
        <p><strong>API Available:</strong> {api ? 'Yes' : 'No'}</p>
      </div>

      <button 
        onClick={runAllTests} 
        disabled={loading || !api}
        style={{
          padding: '10px 20px',
          backgroundColor: '#3498db',
          color: 'white',
          border: 'none',
          borderRadius: '5px',
          cursor: 'pointer'
        }}
      >
        {loading ? 'Testing...' : 'Test API Endpoints'}
      </button>

      <div style={{ marginTop: '20px' }}>
        {Object.entries(results).map(([name, result]) => (
          <div key={name} style={{ 
            marginBottom: '15px', 
            padding: '10px', 
            border: '1px solid #ddd',
            borderRadius: '5px',
            backgroundColor: result.status === 'success' ? '#e8f5e8' : '#ffe8e8'
          }}>
            <h3>{name.toUpperCase()}</h3>
            <p><strong>Status:</strong> {result.status}</p>
            {result.status === 'success' ? (
              <>
                <p><strong>Count:</strong> {result.count}</p>
                <details>
                  <summary>View Data</summary>
                  <pre style={{ fontSize: '12px', overflow: 'auto', maxHeight: '200px' }}>
                    {JSON.stringify(result.data, null, 2)}
                  </pre>
                </details>
              </>
            ) : (
              <>
                <p><strong>Status Code:</strong> {result.statusCode}</p>
                <p><strong>Error:</strong></p>
                <pre style={{ fontSize: '12px', color: 'red' }}>
                  {JSON.stringify(result.error, null, 2)}
                </pre>
              </>
            )}
          </div>
        ))}
      </div>
    </div>
  );
};

export default ApiTest;
