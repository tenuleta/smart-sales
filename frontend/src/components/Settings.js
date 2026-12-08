import React, { useState, useEffect } from 'react';
import { useAuth } from '../contexts/AuthContext';
import { Users, X, Edit, Check, UserPlus, UserCheck, Package } from 'lucide-react';
import CategoryManagement from './CategoryManagement';
import './Settings.css';

const Settings = () => {
  const [activeTab, setActiveTab] = useState('users');
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [editingUser, setEditingUser] = useState(null);
  const [pendingRoleChange, setPendingRoleChange] = useState(null);
  const [success, setSuccess] = useState(null);
  const [userViewMode, setUserViewMode] = useState('active'); // 'active' or 'deactivated'
  const [showCreateUserForm, setShowCreateUserForm] = useState(false);
  const [createUserData, setCreateUserData] = useState({
    username: '',
    email: '',
    password: '',
    first_name: '',
    last_name: '',
    role_id: ''
  });
  const [createUserLoading, setCreateUserLoading] = useState(false);
  const [availableRoles, setAvailableRoles] = useState([]);
  const { api, user } = useAuth();

  // Helper functions for user filtering
  const getActiveUsers = () => users.filter(u => u.is_active);
  const getDeactivatedUsers = () => users.filter(u => !u.is_active);
  const getActiveUsersCount = () => getActiveUsers().length;
  const getDeactivatedUsersCount = () => getDeactivatedUsers().length;
  const getCurrentViewUsers = () => userViewMode === 'active' ? getActiveUsers() : getDeactivatedUsers();

  useEffect(() => {
    fetchData();
    fetchAvailableRoles();
  }, []);

  const fetchAvailableRoles = async () => {
    try {
      const response = await api.get('/api/role-management/available/');
      if (response.data.roles) {
        setAvailableRoles(response.data.roles);
      }
    } catch (err) {
      console.error('Error fetching available roles:', err);
      // Set default roles if API fails
      setAvailableRoles([
        { id: 1, name: 'admin', display_name: 'Administrator' },
        { id: 2, name: 'manager', display_name: 'Manager' },
        { id: 3, name: 'salesperson', display_name: 'Salesperson' }
      ]);
    }
  };

  const fetchData = async () => {
    try {
      setLoading(true);
      setError(null);

      // Check if user has permission to access user management
      const userRole = user?.role?.name;

      if (userRole === 'salesperson') {
        // Salesperson has limited access
        setUsers([]); // No user management for salesperson
      } else if (userRole === 'manager' || userRole === 'admin') {
        // Manager and Admin can access users
        try {
          const usersResponse = await api.get('/api/role-management/users/');
          setUsers(usersResponse.data.users || []);
        } catch (err) {
          console.error('Error fetching data:', err);
          if (err.response?.status === 403) {
            setError('You do not have the necessary permissions to access this data');
          } else {
            setError('Failed to load settings data');
          }
        }
      } else {
        // User has no role or unknown role
        setError('You do not have the necessary permissions to access settings');
      }
    } catch (err) {
      console.error('Error in fetchData:', err);
      if (err.response?.status === 403) {
        setError('You do not have the necessary permissions to access this data');
      } else {
        setError('Failed to load settings data');
      }
    } finally {
      setLoading(false);
    }
  };

  const handleRoleChange = async (userId, newRoleId) => {
    try {
      await api.post('/api/role-management/change/', {
        user_id: userId,
        role_id: newRoleId
      });

      // Update local state - refresh user data
      fetchData();

      setSuccess('User role updated successfully');
      setEditingUser(null);
      setPendingRoleChange(null);
      setTimeout(() => setSuccess(null), 3000);
    } catch (err) {
      console.error('Error updating role:', err);
      if (err.response?.status === 403) {
        setError('You do not have the necessary permissions to change user roles');
      } else {
        setError('Failed to update user role');
      }
      setTimeout(() => setError(null), 3000);
    }
  };

  const handleRoleSelectChange = (userId, newRoleId) => {
    setPendingRoleChange({ userId, newRoleId });
  };

  const confirmRoleChange = () => {
    if (pendingRoleChange) {
      handleRoleChange(pendingRoleChange.userId, pendingRoleChange.newRoleId);
    }
  };

  const cancelRoleChange = () => {
    setPendingRoleChange(null);
    setEditingUser(null);
  };

  const handleUserStatusToggle = async (userId, currentStatus) => {
    try {
      await api.post('/api/role-management/toggle-status/', {
        user_id: userId
      });

      // Update local state
      setUsers(users.map(u =>
        u.id === userId
          ? { ...u, is_active: !currentStatus }
          : u
      ));

      setSuccess('User status updated successfully');
      setTimeout(() => setSuccess(null), 3000);
    } catch (err) {
      console.error('Error updating user status:', err);
      if (err.response?.status === 403) {
        setError('You do not have the necessary permissions to change user status');
      } else {
        setError('Failed to update user status');
      }
      setTimeout(() => setError(null), 3000);
    }
  };

  const handleCreateUserChange = (e) => {
    setCreateUserData({
      ...createUserData,
      [e.target.name]: e.target.value
    });
  };

  const handleCreateUser = async (e) => {
    e.preventDefault();
    setCreateUserLoading(true);
    setError(null);

    try {
      const response = await api.post('/api/auth/create-user/', createUserData);

      if (response.data.success) {
        setSuccess(`User ${createUserData.username} created successfully!`);
        setCreateUserData({
          username: '',
          email: '',
          password: '',
          first_name: '',
          last_name: '',
          role_id: ''
        });
        setShowCreateUserForm(false);

        // Refresh user list
        fetchData();

        setTimeout(() => setSuccess(null), 5000);
      }
    } catch (err) {
      console.error('Error creating user:', err);
      const errorMessage = err.response?.data?.error ||
                          err.response?.data?.message ||
                          'Failed to create user';
      setError(Array.isArray(errorMessage) ? errorMessage.join(', ') : errorMessage);
      setTimeout(() => setError(null), 5000);
    } finally {
      setCreateUserLoading(false);
    }
  };

  const cancelCreateUser = () => {
    setCreateUserData({
      username: '',
      email: '',
      password: '',
      first_name: '',
      last_name: '',
      role_id: ''
    });
    setShowCreateUserForm(false);
    setError(null);
  };



  const canEditUser = (targetUser) => {
    // Check if user is logged in and has role information
    if (!user || !user.role) return false;

    const currentUserRole = user.role?.name;
    const targetUserRole = targetUser.role?.name;

    // Don't allow editing yourself
    if (targetUser.id === user.id) return false;

    // Admins can edit anyone (including other admins, managers, salespersons)
    if (currentUserRole === 'admin') {
      return true;
    }

    // Managers can edit managers, salespersons and users with no role
    if (currentUserRole === 'manager') {
      return !targetUserRole || targetUserRole === 'salesperson' || targetUserRole === 'manager';
    }

    return false;
  };

  const getAvailableRoles = (targetUser) => {
    if (!user || !user.role) return [];

    const currentUserRole = user.role?.name;

    // Define available roles based on user permissions
    const availableRoles = [
      { id: 1, name: 'admin', display_name: 'Administrator' },
      { id: 2, name: 'manager', display_name: 'Manager' },
      { id: 3, name: 'salesperson', display_name: 'Salesperson' }
    ];

    // Admins can assign any role (including admin, manager, salesperson)
    if (currentUserRole === 'admin') {
      return availableRoles;
    }

    // Managers can assign manager and salesperson roles
    if (currentUserRole === 'manager') {
      return availableRoles.filter(role => role.name === 'manager' || role.name === 'salesperson');
    }

    return [];
  };

  if (loading) {
    return (
      <div className="settings-loading">
        <div className="loading-spinner"></div>
        <p>Loading settings...</p>
      </div>
    );
  }

  return (
    <div className="settings-container">
      <div className="settings-header">
        <h1>Settings</h1>
        <p>Manage system settings and user permissions</p>
      </div>

      {error && (
        <div className="alert alert-error">
          <X size={16} />
          {error}
        </div>
      )}

      {success && (
        <div className="alert alert-success">
          <Check size={16} />
          {success}
        </div>
      )}

      <div className="settings-tabs">
        <button
          className={`tab-button ${activeTab === 'users' ? 'active' : ''}`}
          onClick={() => setActiveTab('users')}
        >
          <Users size={16} />
          User Management
        </button>
        {(user?.role?.name === 'manager' || user?.role?.name === 'admin') && (
          <>
            <button
              className={`tab-button ${activeTab === 'categories' ? 'active' : ''}`}
              onClick={() => setActiveTab('categories')}
            >
              <Package size={16} />
              Category Management
            </button>
            {/* Registration tab only for managers, not admins */}
            {user?.role?.name === 'manager' && (
              <button
                className={`tab-button ${activeTab === 'registration' ? 'active' : ''}`}
                onClick={() => setActiveTab('registration')}
              >
                <UserCheck size={16} />
                Registration
              </button>
            )}
          </>
        )}
      </div>

      <div className="settings-content">
        {activeTab === 'users' && (
          <div className="users-section">
            <div className="section-header">
              <h2>User Management</h2>
              <p>Manage user roles and permissions</p>
              {user?.role && (
                <div className="current-user-info">
                  <span className="current-role">
                    Your role: <strong>{user.role.display_name}</strong>
                  </span>
                  <span className="permission-info">
                    {user.role.name === 'admin' && 'You can manage all users and assign any role including admin, manager, and salesperson'}
                    {user.role.name === 'manager' && 'You can manage manager and salesperson roles and user status'}
                    {user.role.name === 'salesperson' && 'You have read-only access to user management'}
                  </span>
                </div>
              )}
            </div>



            {/* Show permission message for salespersons */}
            {user?.role?.name === 'salesperson' && (
              <div className="permission-notice">
                <div className="notice-icon">🔒</div>
                <div className="notice-content">
                  <h3>Limited Access</h3>
                  <p>
                    As a <strong>Salesperson</strong>, you do not have the necessary permissions to access user management data.
                    This section is only available to <strong>Managers</strong> and <strong>Administrators</strong>.
                  </p>
                </div>
              </div>
            )}



            {/* User View Toggle - only for managers and admins */}
            {(user?.role?.name === 'manager' || user?.role?.name === 'admin') && (
              <div className="user-view-toggle">
                <button
                  className={`toggle-btn ${userViewMode === 'active' ? 'active' : ''}`}
                  onClick={() => setUserViewMode('active')}
                >
                  Active Users ({getActiveUsersCount()})
                </button>
                <button
                  className={`toggle-btn ${userViewMode === 'deactivated' ? 'active' : ''}`}
                  onClick={() => setUserViewMode('deactivated')}
                >
                  Deactivated Users ({getDeactivatedUsersCount()})
                </button>
              </div>
            )}

            {/* Users table - only for managers and admins */}
            {(user?.role?.name === 'manager' || user?.role?.name === 'admin') && (
              <div className="users-table-container">
                {getCurrentViewUsers().length === 0 ? (
                  <div className="empty-state">
                    <div className="empty-state-icon">
                      {userViewMode === 'active' ? '👥' : '🚫'}
                    </div>
                    <h3>
                      {userViewMode === 'active'
                        ? 'No active users found'
                        : 'No deactivated users found'
                      }
                    </h3>
                    <p>
                      {userViewMode === 'active'
                        ? 'All users are currently deactivated.'
                        : 'All users are currently active.'
                      }
                    </p>
                  </div>
                ) : (
                  <table className="users-table">
                    <thead>
                      <tr>
                        <th>User</th>
                        <th>Email</th>
                        <th>Role</th>
                        <th>Status</th>
                        <th>Actions</th>
                      </tr>
                    </thead>
                    <tbody>
                      {getCurrentViewUsers().map(userItem => (
                    <tr key={userItem.id} className="user-row">
                      <td>
                        <div className="user-info">
                          <div className="user-avatar">
                            {userItem.first_name?.charAt(0) || userItem.username?.charAt(0) || 'U'}
                          </div>
                          <div className="user-details">
                            <div className="user-name">
                              {userItem.first_name && userItem.last_name 
                                ? `${userItem.first_name} ${userItem.last_name}`
                                : userItem.username
                              }
                            </div>
                            <div className="user-username">@{userItem.username}</div>
                          </div>
                        </div>
                      </td>
                      <td>{userItem.email}</td>
                      <td>
                        {editingUser === userItem.id ? (
                          <div className="role-edit-container">
                            <select
                              className="role-select"
                              defaultValue={userItem.role?.id || ''}
                              onChange={(e) => handleRoleSelectChange(userItem.id, parseInt(e.target.value) || null)}
                            >
                              <option value="">No Role</option>
                              {getAvailableRoles(userItem).map(role => (
                                <option key={role.id} value={role.id}>
                                  {role.display_name}
                                </option>
                              ))}
                            </select>
                            {pendingRoleChange && pendingRoleChange.userId === userItem.id && (
                              <div className="role-confirm-buttons">
                                <button
                                  className="confirm-btn"
                                  onClick={confirmRoleChange}
                                  title="Confirm Role Change"
                                >
                                  <Check size={12} />
                                  ✓ Confirm
                                </button>
                                <button
                                  className="cancel-btn"
                                  onClick={cancelRoleChange}
                                  title="Cancel"
                                >
                                  <X size={12} />
                                  ✗ Cancel
                                </button>
                              </div>
                            )}
                          </div>
                        ) : (
                          <span className="role-text">
                            {userItem.role?.display_name || 'No Role'}
                          </span>
                        )}
                      </td>
                      <td>
                        <div className="status-with-dot">
                          <span className={`status-dot ${userItem.is_active ? 'active' : 'inactive'}`}></span>
                          <span className="status-text">{userItem.is_active ? 'Active' : 'Inactive'}</span>
                        </div>
                      </td>
                      <td>
                        <div className="action-buttons">
                          {canEditUser(userItem) && (
                            <>
                              {editingUser === userItem.id ? (
                                <button
                                  className="action-btn cancel-btn icon-only"
                                  onClick={cancelRoleChange}
                                  title="Cancel Edit"
                                >
                                  <X size={14} />
                                </button>
                              ) : (
                                <button
                                  className="action-btn edit-btn icon-only"
                                  onClick={() => setEditingUser(userItem.id)}
                                  title="Edit Role"
                                >
                                  <Edit size={14} />
                                </button>
                              )}
                              <button
                                className={`action-btn ${userItem.is_active ? 'deactivate-btn' : 'activate-btn'} icon-only`}
                                onClick={() => handleUserStatusToggle(userItem.id, userItem.is_active)}
                                title={userItem.is_active ? 'Deactivate User' : 'Activate User'}
                                disabled={editingUser === userItem.id}
                              >
                                {userItem.is_active ? '🔒' : '🔓'}
                              </button>
                            </>
                          )}
                          {!canEditUser(userItem) && userItem.id !== user.id && (
                            <span className="no-permission">🚫 No permission</span>
                          )}
                          {userItem.id === user.id && (
                            <span className="self-user">👤 You</span>
                          )}
                        </div>
                      </td>
                      </tr>
                      ))}
                    </tbody>
                  </table>
                )}
              </div>
            )}
          </div>
        )}

        {activeTab === 'categories' && (
          <CategoryManagement />
        )}

        {activeTab === 'registration' && user?.role?.name === 'manager' && (
          <div className="registration-section">
            <div className="section-header">
              <h2>User Registration</h2>
              <p>Create new users and assign them specific roles</p>
              {user?.role && (
                <div className="current-user-info">
                  <span className="current-role">
                    Your role: <strong>{user.role.display_name}</strong>
                  </span>
                  <span className="permission-info">
                    You can create administrator and salesperson users
                  </span>
                </div>
              )}
            </div>

            <div className="create-user-section">
              <div className="section-header">
                <h3>Create New User</h3>
                <p>Add new users to the system with specific roles and send them welcome emails</p>
              </div>

              {!showCreateUserForm ? (
                <div className="create-user-intro">
                  <div className="intro-content">
                    <div className="intro-icon">
                      <UserPlus size={48} />
                    </div>
                    <h4>Ready to add a new team member?</h4>
                    <p>Create user accounts for new team members and they'll receive a welcome email with their login credentials.</p>
                    <ul className="feature-list">
                      <li>✅ Automatic welcome email with credentials</li>
                      <li>✅ Role-based access control</li>
                      <li>✅ Secure password generation</li>
                      <li>✅ Instant system access</li>
                    </ul>
                  </div>
                  <button
                    className="btn-primary create-user-btn"
                    onClick={() => setShowCreateUserForm(true)}
                  >
                    <UserPlus size={16} />
                    Create New User
                  </button>
                </div>
              ) : (
                <div className="create-user-form-container">
                  <form onSubmit={handleCreateUser} className="create-user-form">
                    <div className="form-row">
                      <div className="form-group">
                        <label htmlFor="first_name">First Name <span className="required">*</span></label>
                        <input
                          type="text"
                          id="first_name"
                          name="first_name"
                          value={createUserData.first_name}
                          onChange={handleCreateUserChange}
                          required
                          disabled={createUserLoading}
                          placeholder="First name"
                        />
                      </div>
                      <div className="form-group">
                        <label htmlFor="last_name">Last Name <span className="required">*</span></label>
                        <input
                          type="text"
                          id="last_name"
                          name="last_name"
                          value={createUserData.last_name}
                          onChange={handleCreateUserChange}
                          required
                          disabled={createUserLoading}
                          placeholder="Last name"
                        />
                      </div>
                    </div>

                    <div className="form-row">
                      <div className="form-group">
                        <label htmlFor="username">Username <span className="required">*</span></label>
                        <input
                          type="text"
                          id="username"
                          name="username"
                          value={createUserData.username}
                          onChange={handleCreateUserChange}
                          required
                          disabled={createUserLoading}
                          placeholder="Username"
                        />
                      </div>
                      <div className="form-group">
                        <label htmlFor="email">Email <span className="required">*</span></label>
                        <input
                          type="email"
                          id="email"
                          name="email"
                          value={createUserData.email}
                          onChange={handleCreateUserChange}
                          required
                          disabled={createUserLoading}
                          placeholder="Email address"
                        />
                      </div>
                    </div>

                    <div className="form-row">
                      <div className="form-group">
                        <label htmlFor="password">Password <span className="required">*</span></label>
                        <input
                          type="password"
                          id="password"
                          name="password"
                          value={createUserData.password}
                          onChange={handleCreateUserChange}
                          required
                          disabled={createUserLoading}
                          placeholder="Password"
                        />
                        <small className="form-help">This password will be sent to the user via email</small>
                      </div>
                      <div className="form-group">
                        <label htmlFor="role_id">Role <span className="required">*</span></label>
                        <select
                          id="role_id"
                          name="role_id"
                          value={createUserData.role_id}
                          onChange={handleCreateUserChange}
                          required
                          disabled={createUserLoading}
                        >
                          <option value="">Select role</option>
                          {availableRoles
                            .filter(role => {
                              // Both admins and managers can create admin and salesperson users
                              const currentUserRole = user?.role?.name;
                              if (currentUserRole === 'admin' || currentUserRole === 'manager') {
                                return role.name === 'admin' || role.name === 'salesperson';
                              }
                              return false;
                            })
                            .map(role => (
                              <option key={role.id} value={role.id}>
                                {role.display_name}
                              </option>
                            ))
                          }
                        </select>
                        <small className="form-help">
                          {user?.role?.name === 'admin'
                            ? 'As an admin, you can create administrator and salesperson users'
                            : user?.role?.name === 'manager'
                            ? 'As a manager, you can create administrator and salesperson users'
                            : 'You can create users based on your permissions'
                          }
                        </small>
                      </div>
                    </div>

                    <div className="form-actions">
                      <button
                        type="button"
                        className="btn-secondary"
                        onClick={cancelCreateUser}
                        disabled={createUserLoading}
                      >
                        Cancel
                      </button>
                      <button
                        type="submit"
                        className="btn-primary"
                        disabled={createUserLoading}
                      >
                        {createUserLoading ? (
                          <>
                            <span className="loading-spinner"></span>
                            Creating User...
                          </>
                        ) : (
                          <>
                            <UserPlus size={16} />
                            Create User & Send Email
                          </>
                        )}
                      </button>
                    </div>
                  </form>
                </div>
              )}
            </div>
          </div>
        )}

      </div>
    </div>
  );
};

export default Settings;
