import React from 'react';
import { X, Users, Clock, UserCheck, Shield, User, Activity } from 'lucide-react';
import './ActiveUsersModal.css';

const ActiveUsersModal = ({ isOpen, onClose, activeUsersData }) => {
  if (!isOpen) return null;

  const formatDate = (dateString) => {
    if (!dateString) return 'Never';
    const date = new Date(dateString);
    const now = new Date();
    const diffInHours = Math.floor((now - date) / (1000 * 60 * 60));

    if (diffInHours < 1) return 'Just now';
    if (diffInHours < 24) return `${diffInHours} hours ago`;
    if (diffInHours < 48) return 'Yesterday';
    return date.toLocaleDateString();
  };

  const getRoleIcon = (role) => {
    switch (role?.toLowerCase()) {
      case 'admin':
        return <Shield className="role-icon admin" size={14} />;
      case 'manager':
        return <UserCheck className="role-icon manager" size={14} />;
      case 'salesperson':
        return <User className="role-icon salesperson" size={14} />;
      default:
        return <User className="role-icon default" size={14} />;
    }
  };

  const getRoleColor = (role) => {
    switch (role?.toLowerCase()) {
      case 'admin':
        return '#dc2626';
      case 'manager':
        return '#f59e0b';
      case 'salesperson':
        return '#10b981';
      default:
        return '#6b7280';
    }
  };

  return (
    <div className="active-users-modal-overlay" onClick={onClose}>
      <div className="active-users-modal-content" onClick={(e) => e.stopPropagation()}>
        {/* Modal Header */}
        <div className="active-users-modal-header">
          <div className="modal-title-section">
            <div className="modal-icon-wrapper">
              <Users className="modal-icon" size={20} />
            </div>
            <div className="modal-title-text">
              <h2>Active Users Dashboard</h2>
              <p>Monitor user activity and engagement metrics</p>
            </div>
          </div>
          <button className="modal-close-btn" onClick={onClose}>
            <X size={24} />
          </button>
        </div>

        {/* Modal Body */}
        <div className="active-users-modal-body">
          {/* Activity Summary Cards */}
          <div className="activity-summary-section">
            <h3 className="section-title">Activity Overview</h3>
            <div className="activity-cards-grid">
              <div className="activity-card total-users">
                <div className="card-icon">
                  <Users size={20} />
                </div>
                <div className="card-content">
                  <div className="card-value">{activeUsersData.total_users || 0}</div>
                  <div className="card-label">Total Users</div>
                </div>
              </div>

              <div className="activity-card active-30">
                <div className="card-icon">
                  <Activity size={20} />
                </div>
                <div className="card-content">
                  <div className="card-value">{activeUsersData.active_last_30_days || 0}</div>
                  <div className="card-label">Active (30 days)</div>
                  <div className="card-percentage">{activeUsersData.activity_percentage || 0}%</div>
                </div>
              </div>

              <div className="activity-card active-7">
                <div className="card-icon">
                  <Clock size={20} />
                </div>
                <div className="card-content">
                  <div className="card-value">{activeUsersData.active_last_7_days || 0}</div>
                  <div className="card-label">Active (7 days)</div>
                </div>
              </div>

              <div className="activity-card active-24">
                <div className="card-icon">
                  <Clock size={20} />
                </div>
                <div className="card-content">
                  <div className="card-value">{activeUsersData.active_last_24_hours || 0}</div>
                  <div className="card-label">Active (24 hours)</div>
                </div>
              </div>
            </div>
          </div>

          {/* Users by Role Section */}
          <div className="users-by-role-section">
            <h3 className="section-title">Users by Role</h3>
            <div className="role-cards-grid">
              {Object.entries(activeUsersData.users_by_role || {}).map(([role, stats]) => (
                <div key={role} className="role-card">
                  <div className="role-card-header">
                    <div className="role-icon-wrapper" style={{ color: getRoleColor(role) }}>
                      {getRoleIcon(role)}
                    </div>
                    <div className="role-info">
                      <div className="role-name" style={{ color: getRoleColor(role) }}>
                        {role.charAt(0).toUpperCase() + role.slice(1)}
                      </div>
                    </div>
                  </div>
                  <div className="role-stats">
                    <div className="role-stat">
                      <div className="stat-value">{stats.total || 0}</div>
                      <div className="stat-label">Total</div>
                    </div>
                    <div className="role-stat">
                      <div className="stat-value">{stats.active_30_days || 0}</div>
                      <div className="stat-label">Active</div>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Recent Active Users Table */}
          <div className="recent-users-section">
            <h3 className="section-title">Recently Active Users</h3>
            <div className="users-table-wrapper">
              <table className="users-table">
                <thead>
                  <tr>
                    <th>User Information</th>
                    <th>Role</th>
                    <th>Last Login</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {activeUsersData.recent_active_users?.map((user) => (
                    <tr key={user.id}>
                      <td>
                        <div className="user-info">
                          <div className="user-avatar">
                            {user.first_name?.charAt(0) || user.username?.charAt(0) || 'U'}
                          </div>
                          <div className="user-details">
                            <div className="user-name">
                              {user.first_name && user.last_name
                                ? `${user.first_name} ${user.last_name}`
                                : user.username
                              }
                            </div>
                            <div className="user-email">{user.email}</div>
                          </div>
                        </div>
                      </td>
                      <td>
                        <div className="role-badge" style={{ color: getRoleColor(user.role) }}>
                          {getRoleIcon(user.role)}
                          <span className="role-text">{user.role_display || user.role}</span>
                        </div>
                      </td>
                      <td className="last-login">{formatDate(user.last_login)}</td>
                      <td>
                        <span className={`status-badge ${user.is_active ? 'active' : 'inactive'}`}>
                          {user.is_active ? 'Active' : 'Inactive'}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default ActiveUsersModal;