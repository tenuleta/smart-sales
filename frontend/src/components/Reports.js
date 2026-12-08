import React, { useState, useEffect } from 'react';
import { useAuth } from '../contexts/AuthContext';
import SalesRepPerformanceReport from './SalesRepPerformanceReport';
import FinancialReport from './FinancialReport';
import DetailedReport from './reports/DetailedReport';
import { DollarSign, Users, Calendar, Filter, FileText } from 'lucide-react';
import './Reports.css';

const Reports = () => {
  const [activeTab, setActiveTab] = useState('sales-rep-performance');
  const [dateRange, setDateRange] = useState({
    start_date: '',
    end_date: ''
  });
  const [period, setPeriod] = useState('monthly');
  const [loading, setLoading] = useState(false);
  const [userRole, setUserRole] = useState('manager'); // Default to manager for testing
  const { user, api } = useAuth();

  useEffect(() => {
    // Get user role for access control
    console.log('User object:', user);
    console.log('API instance:', api);
    console.log('Access token:', localStorage.getItem('access_token'));

    if (user && user.profile && user.profile.role) {
      setUserRole(user.profile.role.name);
      console.log('User role set to:', user.profile.role.name);
    } else if (user && user.is_superuser) {
      // If user is superuser, set as admin
      setUserRole('admin');
      console.log('User role set to admin (superuser)');
    } else if (user && user.is_staff) {
      // If user is staff, set as manager
      setUserRole('manager');
      console.log('User role set to manager (staff)');
    } else {
      // Default to manager for testing purposes
      setUserRole('manager');
      console.log('User role defaulted to manager');
    }
  }, [user]);

  const tabs = [
    {
      id: 'sales-rep-performance',
      label: 'Sales Rep Performance',
      icon: Users,
      description: 'Individual sales metrics and rankings',
      accessLevel: 'manager'
    },
    {
      id: 'financial',
      label: 'Financial Reports',
      icon: DollarSign,
      description: 'Profit margins and cash flow analysis',
      accessLevel: 'manager'
    },
    {
      id: 'detailed',
      label: 'Detailed Report',
      icon: FileText,
      description: 'Comprehensive product-level sales and financial data',
      accessLevel: 'manager'
    }
  ];

  // Filter tabs based on user role
  const availableTabs = tabs.filter(tab => {
    if (tab.accessLevel === 'salesperson') return true;
    if (tab.accessLevel === 'manager') return ['manager', 'admin'].includes(userRole);
    return false;
  });

  // Debug logging
  console.log('Current user role:', userRole);
  console.log('Available tabs:', availableTabs.map(tab => tab.label));
  console.log('All tabs:', tabs.map(tab => `${tab.label} (${tab.accessLevel})`));

  const handleDateRangeChange = (field, value) => {
    setDateRange(prev => ({
      ...prev,
      [field]: value
    }));
  };

  const renderTabContent = () => {
    const commonProps = {
      dateRange,
      period,
      userRole,
      loading,
      setLoading,
      api,
      handleDateRangeChange,
      setPeriod
    };

    switch (activeTab) {
      case 'sales-rep-performance':
        return <SalesRepPerformanceReport {...commonProps} />;
      case 'financial':
        return <FinancialReport {...commonProps} />;
      case 'detailed':
        return <DetailedReport {...commonProps} />;
      default:
        return <SalesRepPerformanceReport {...commonProps} />;
    }
  };

  return (
    <div className="reports-container">
      {/* Tab Navigation */}
      <div className="reports-tabs">
        {availableTabs.map(tab => {
          const IconComponent = tab.icon;
          return (
            <button
              key={tab.id}
              className={`tab-button ${activeTab === tab.id ? 'active' : ''}`}
              onClick={() => setActiveTab(tab.id)}
            >
              <IconComponent size={20} />
              <div className="tab-content">
                <span className="tab-label">{tab.label}</span>
                <span className="tab-description">{tab.description}</span>
              </div>
            </button>
          );
        })}
      </div>

      {/* Tab Content */}
      <div className="reports-content">
        {loading && (
          <div className="loading-overlay">
            <div className="loading-spinner"></div>
            <p>Loading report data...</p>
          </div>
        )}
        {renderTabContent()}
      </div>
    </div>
  );
};

export default Reports;
