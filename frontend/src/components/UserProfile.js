import React, { useState, useRef, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import {
  autoFormatEthiopianPhone,
  validateEthiopianPhone,
  getCleanEthiopianPhone,
  formatEthiopianPhone,
  getEthiopianPhoneExample
} from '../utils/phoneUtils';
import './UserProfile.css';

const UserProfile = () => {
  const navigate = useNavigate();
  const [isDropdownOpen, setIsDropdownOpen] = useState(false);
  const [showProfileModal, setShowProfileModal] = useState(false);
  const [isEditing, setIsEditing] = useState(false);
  const [editFormData, setEditFormData] = useState({});
  const [editLoading, setEditLoading] = useState(false);
  const [editError, setEditError] = useState('');
  const [showPasswordForm, setShowPasswordForm] = useState(false);
  const [passwordData, setPasswordData] = useState({
    current_password: '',
    new_password: '',
    confirm_password: ''
  });
  const [passwordError, setPasswordError] = useState('');
  const [passwordLoading, setPasswordLoading] = useState(false);
  const [passwordSuccess, setPasswordSuccess] = useState('');
  const [showPasswords, setShowPasswords] = useState({
    current: false,
    new: false,
    confirm: false
  });
  const dropdownRef = useRef(null);
  const { user, logout, updateProfile, changePassword } = useAuth();

  // Utility function to format dates nicely
  const formatDate = (dateString) => {
    if (!dateString) return 'N/A';
    try {
      const date = new Date(dateString);
      return date.toLocaleDateString('en-US', {
        year: 'numeric',
        month: 'short',
        day: 'numeric'
      });
    } catch (error) {
      return 'Invalid Date';
    }
  };

  // Close dropdown when clicking outside
  useEffect(() => {
    const handleClickOutside = (event) => {
      if (dropdownRef.current && !dropdownRef.current.contains(event.target)) {
        setIsDropdownOpen(false);
      }
    };

    document.addEventListener('mousedown', handleClickOutside);
    return () => {
      document.removeEventListener('mousedown', handleClickOutside);
    };
  }, []);

  const handleLogout = async () => {
    try {
      await logout();
      setIsDropdownOpen(false);
      setShowProfileModal(false);
    } catch (error) {
      console.error('Logout error:', error);
    }
  };

  const handleProfile = () => {
    setShowProfileModal(true);
    setIsDropdownOpen(false);
    setIsEditing(false);
    setEditError('');
  };

  const handleCloseProfileModal = () => {
    setShowProfileModal(false);
    setIsEditing(false);
    setEditError('');
  };

  const handleEditProfile = () => {
    setIsEditing(true);
    setEditFormData({
      username: user?.username || '',
      email: user?.email || '',
      first_name: user?.first_name || '',
      last_name: user?.last_name || '',
      phone: user?.profile?.phone ? formatEthiopianPhone(user.profile.phone) : '',
      department: user?.profile?.department || ''
    });
    setEditError('');
  };

  const handleCancelEdit = () => {
    setIsEditing(false);
    setEditFormData({});
    setEditError('');
  };

  const handlePasswordFormToggle = () => {
    setShowPasswordForm(!showPasswordForm);
    setPasswordError('');
    setPasswordSuccess('');
    setPasswordData({
      current_password: '',
      new_password: '',
      confirm_password: ''
    });
    setShowPasswords({
      current: false,
      new: false,
      confirm: false
    });
  };

  const handlePasswordChange = (e) => {
    const { name, value } = e.target;
    setPasswordData(prev => ({
      ...prev,
      [name]: value
    }));
    setPasswordError('');
    setPasswordSuccess('');
  };

  const togglePasswordVisibility = (field) => {
    setShowPasswords(prev => ({
      ...prev,
      [field]: !prev[field]
    }));
  };

  const validatePasswordForm = () => {
    if (!passwordData.current_password) {
      setPasswordError('Current password is required');
      return false;
    }
    if (!passwordData.new_password) {
      setPasswordError('New password is required');
      return false;
    }
    if (!passwordData.confirm_password) {
      setPasswordError('Password confirmation is required');
      return false;
    }
    if (passwordData.new_password !== passwordData.confirm_password) {
      setPasswordError('New password and confirmation do not match');
      return false;
    }
    if (passwordData.new_password.length < 8) {
      setPasswordError('New password must be at least 8 characters long');
      return false;
    }
    return true;
  };

  const handlePasswordSubmit = async () => {
    if (!validatePasswordForm()) {
      return;
    }

    setPasswordLoading(true);
    setPasswordError('');

    try {
      const result = await changePassword(passwordData);

      if (result.success) {
        setPasswordSuccess('Password changed successfully!');
        setPasswordData({
          current_password: '',
          new_password: '',
          confirm_password: ''
        });
        setShowPasswords({
          current: false,
          new: false,
          confirm: false
        });
        // Auto-hide success message after 3 seconds
        setTimeout(() => {
          setPasswordSuccess('');
          setShowPasswordForm(false);
        }, 3000);
      } else {
        setPasswordError(result.error || 'Password change failed');
      }
    } catch (error) {
      setPasswordError('An unexpected error occurred');
    } finally {
      setPasswordLoading(false);
    }
  };

  const handleEditFormChange = (e) => {
    const { name, value } = e.target;

    if (name === 'phone') {
      // Auto-format Ethiopian phone number as user types
      const formattedPhone = autoFormatEthiopianPhone(value, editFormData.phone);
      setEditFormData({
        ...editFormData,
        [name]: formattedPhone,
      });
    } else {
      setEditFormData({
        ...editFormData,
        [name]: value,
      });
    }

    if (editError) setEditError('');
  };

  const handleSaveProfile = async () => {
    setEditLoading(true);
    setEditError('');

    // Basic validation
    if (!editFormData.username?.trim()) {
      setEditError('Username is required');
      setEditLoading(false);
      return;
    }

    if (!editFormData.email?.trim()) {
      setEditError('Email is required');
      setEditLoading(false);
      return;
    }

    // Email validation
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    if (!emailRegex.test(editFormData.email)) {
      setEditError('Please enter a valid email address');
      setEditLoading(false);
      return;
    }

    // Phone validation (if provided)
    if (editFormData.phone && editFormData.phone.trim()) {
      const phoneValidation = validateEthiopianPhone(editFormData.phone);
      if (!phoneValidation.isValid) {
        setEditError(phoneValidation.message);
        setEditLoading(false);
        return;
      }
    }

    // Clean phone number for submission
    const submissionData = {
      ...editFormData,
      phone: editFormData.phone ? getCleanEthiopianPhone(editFormData.phone) : ''
    };

    try {
      const result = await updateProfile(submissionData);
      if (result.success) {
        setIsEditing(false);
        setEditFormData({});
      } else {
        setEditError(result.error || 'Failed to update profile');
      }
    } catch (error) {
      setEditError('Failed to update profile');
    } finally {
      setEditLoading(false);
    }
  };

  const handleSettings = () => {
    navigate('/settings');
    setIsDropdownOpen(false);
    setShowProfileModal(false);
  };

  return (
    <>
      <div className="user-profile" ref={dropdownRef}>
        <button
          className="profile-button"
          onClick={() => setIsDropdownOpen(!isDropdownOpen)}
        >
          <div className="profile-avatar">
            <span className="avatar-text">
              {user?.first_name?.charAt(0)?.toUpperCase() || user?.username?.charAt(0)?.toUpperCase() || 'U'}
            </span>
          </div>
          <span className="dropdown-arrow">▼</span>
        </button>

        {isDropdownOpen && (
          <div className="profile-dropdown">
            <div className="dropdown-header">
              <div className="user-info">
                <div className="user-name">
                  {user?.first_name && user?.last_name
                    ? `${user.first_name} ${user.last_name}`
                    : user?.username || 'User'}
                </div>
                <div className="user-email">{user?.email || 'user@smartsales.com'}</div>
              </div>
            </div>

            <div className="dropdown-divider"></div>

            <div className="dropdown-menu">
              <button className="dropdown-item" onClick={handleProfile}>
                <span className="item-icon">👤</span>
                <span className="item-text">View Profile</span>
              </button>

              <button className="dropdown-item" onClick={handleSettings}>
                <span className="item-icon">⚙️</span>
                <span className="item-text">Settings</span>
              </button>

              <div className="dropdown-divider"></div>

              <button className="dropdown-item logout" onClick={handleLogout}>
                <span className="item-icon">🚪</span>
                <span className="item-text">Logout</span>
              </button>
            </div>
          </div>
        )}
      </div>

      {/* New Responsive Profile Modal */}
      {showProfileModal && (
        <div className="new-profile-overlay" onClick={handleCloseProfileModal}>
          <div className="new-profile-modal" onClick={(e) => e.stopPropagation()}>

            {!isEditing ? (
              <>
                {/* Modal Header */}
                <div className="new-modal-header">
                  <h2 className="modal-title">User Profile</h2>
                  <div className="header-actions">
                    <button className="edit-profile-btn" onClick={handleEditProfile}>
                      <span className="edit-icon">✏️</span>
                      Edit Profile
                    </button>
                    <button className="close-modal-btn" onClick={handleCloseProfileModal}>
                      ×
                    </button>
                  </div>
                </div>

                {/* Modal Body */}
                <div className="new-modal-body">
                  {/* User Info Card */}
                  <div className="user-info-card">
                    <div className="user-avatar-section">
                      <div className="new-user-avatar">
                        <span className="avatar-letter">
                          {user?.first_name?.charAt(0)?.toUpperCase() || user?.username?.charAt(0)?.toUpperCase() || 'U'}
                        </span>
                      </div>
                      <div className="user-basic-info">
                        <h3 className="user-full-name">
                          {user?.first_name && user?.last_name
                            ? `${user.first_name} ${user.last_name}`
                            : user?.username || 'User'}
                        </h3>
                        <p className="user-email-text">{user?.email || 'user@smartsales.com'}</p>
                        <span className="user-role-badge">
                          {user?.role?.display_name || user?.profile?.role?.display_name || 'No Role Assigned'}
                        </span>
                      </div>
                    </div>
                  </div>

                  {/* Profile Details Grid */}
                  <div className="profile-details-grid">
                    {/* Account Information */}
                    <div className="detail-card">
                      <h4 className="card-title">Account Information</h4>
                      <div className="detail-list">
                        <div className="detail-row">
                          <span className="detail-key">Username</span>
                          <span className="detail-val">{user?.username || 'N/A'}</span>
                        </div>
                        <div className="detail-row">
                          <span className="detail-key">Email</span>
                          <span className="detail-val">{user?.email || 'N/A'}</span>
                        </div>
                        <div className="detail-row">
                          <span className="detail-key">Phone</span>
                          <span className="detail-val">
                            {user?.profile?.phone ? formatEthiopianPhone(user.profile.phone) : 'Not provided'}
                          </span>
                        </div>
                        <div className="detail-row">
                          <span className="detail-key">Member Since</span>
                          <span className="detail-val">{formatDate(user?.date_joined)}</span>
                        </div>
                        {user?.profile?.hire_date && (
                          <div className="detail-row">
                            <span className="detail-key">Hire Date</span>
                            <span className="detail-val">{formatDate(user.profile.hire_date)}</span>
                          </div>
                        )}
                      </div>
                    </div>

                    {/* Role & Status */}
                    <div className="detail-card">
                      <h4 className="card-title">Role & Status</h4>
                      <div className="detail-list">
                        <div className="detail-row">
                          <span className="detail-key">Role</span>
                          <span className="detail-val role-value">
                            {user?.role?.display_name || user?.profile?.role?.display_name || 'No Role'}
                          </span>
                        </div>
                        <div className="detail-row">
                          <span className="detail-key">Status</span>
                          <span className={`detail-val status-value ${user?.profile?.is_active ? 'active' : 'inactive'}`}>
                            {user?.profile?.is_active ? 'Active' : 'Inactive'}
                          </span>
                        </div>
                        {user?.is_staff && (
                          <div className="detail-row">
                            <span className="detail-key">Staff</span>
                            <span className="detail-val staff-value">Yes</span>
                          </div>
                        )}
                        {user?.last_login && (
                          <div className="detail-row">
                            <span className="detail-key">Last Login</span>
                            <span className="detail-val">{formatDate(user.last_login)}</span>
                          </div>
                        )}
                      </div>
                    </div>
                  </div>

                  {/* Password Change Section */}
                  <div className="password-change-section">
                    <div className="password-section-header">
                      <h4 className="section-title">Security Settings</h4>
                      <button
                        className="toggle-password-btn"
                        onClick={handlePasswordFormToggle}
                      >
                        {showPasswordForm ? 'Cancel' : 'Change Password'}
                      </button>
                    </div>

                    {showPasswordForm && (
                      <div className="password-form-container">
                        {passwordError && (
                          <div className="password-error">
                            <span className="error-icon">⚠</span>
                            {passwordError}
                          </div>
                        )}

                        {passwordSuccess && (
                          <div className="password-success">
                            <span className="success-icon">✓</span>
                            {passwordSuccess}
                          </div>
                        )}

                        <div className="password-form">
                          <div className="password-field">
                            <label htmlFor="current_password">Current Password</label>
                            <div className="password-input-wrapper">
                              <input
                                type={showPasswords.current ? "text" : "password"}
                                id="current_password"
                                name="current_password"
                                value={passwordData.current_password}
                                onChange={handlePasswordChange}
                                disabled={passwordLoading}
                                placeholder="Enter current password"
                              />
                              <button
                                type="button"
                                className="password-toggle"
                                onClick={() => togglePasswordVisibility('current')}
                              >
                                {showPasswords.current ? '👁️' : '👁️‍🗨️'}
                              </button>
                            </div>
                          </div>

                          <div className="password-field">
                            <label htmlFor="new_password">New Password</label>
                            <div className="password-input-wrapper">
                              <input
                                type={showPasswords.new ? "text" : "password"}
                                id="new_password"
                                name="new_password"
                                value={passwordData.new_password}
                                onChange={handlePasswordChange}
                                disabled={passwordLoading}
                                placeholder="Enter new password"
                              />
                              <button
                                type="button"
                                className="password-toggle"
                                onClick={() => togglePasswordVisibility('new')}
                              >
                                {showPasswords.new ? '👁️' : '👁️‍🗨️'}
                              </button>
                            </div>
                          </div>

                          <div className="password-field">
                            <label htmlFor="confirm_password">Confirm New Password</label>
                            <div className="password-input-wrapper">
                              <input
                                type={showPasswords.confirm ? "text" : "password"}
                                id="confirm_password"
                                name="confirm_password"
                                value={passwordData.confirm_password}
                                onChange={handlePasswordChange}
                                disabled={passwordLoading}
                                placeholder="Confirm new password"
                              />
                              <button
                                type="button"
                                className="password-toggle"
                                onClick={() => togglePasswordVisibility('confirm')}
                              >
                                {showPasswords.confirm ? '👁️' : '👁️‍🗨️'}
                              </button>
                            </div>
                          </div>

                          <div className="password-actions">
                            <button
                              type="button"
                              onClick={handlePasswordFormToggle}
                              className="cancel-password-btn"
                              disabled={passwordLoading}
                            >
                              Cancel
                            </button>
                            <button
                              type="button"
                              onClick={handlePasswordSubmit}
                              className="save-password-btn"
                              disabled={passwordLoading}
                            >
                              {passwordLoading ? (
                                <>
                                  <span className="loading-spinner"></span>
                                  Changing...
                                </>
                              ) : (
                                'Change Password'
                              )}
                            </button>
                          </div>
                        </div>
                      </div>
                    )}
                  </div>
                </div>
              </>
            ) : (
                /* Edit Mode */
                <>
                  {/* Modal Header - Edit Mode */}
                  <div className="new-modal-header">
                    <h2 className="modal-title">Edit Profile</h2>
                    <div className="header-actions">
                      <button className="cancel-edit-btn" onClick={handleCancelEdit}>
                        Cancel
                      </button>
                      <button className="close-modal-btn" onClick={handleCloseProfileModal}>
                        ×
                      </button>
                    </div>
                  </div>

                  {/* Modal Body - Edit Mode */}
                  <div className="new-modal-body">
                    <div className="edit-profile-form">
                  {editError && (
                    <div className="form-error">
                      <span className="error-icon">⚠</span>
                      {editError}
                    </div>
                  )}

                  <div className="form-sections">
                    <div className="form-section">
                      <h4 className="form-section-title">Personal Information</h4>

                      <div className="form-row">
                        <div className="form-group">
                          <label htmlFor="first_name">First Name</label>
                          <input
                            type="text"
                            id="first_name"
                            name="first_name"
                            value={editFormData.first_name || ''}
                            onChange={handleEditFormChange}
                            disabled={editLoading}
                            placeholder="First name"
                          />
                        </div>
                        <div className="form-group">
                          <label htmlFor="last_name">Last Name</label>
                          <input
                            type="text"
                            id="last_name"
                            name="last_name"
                            value={editFormData.last_name || ''}
                            onChange={handleEditFormChange}
                            disabled={editLoading}
                            placeholder="Last name"
                          />
                        </div>
                      </div>

                      <div className="form-row">
                        <div className="form-group">
                          <label htmlFor="username">Username *</label>
                          <input
                            type="text"
                            id="username"
                            name="username"
                            value={editFormData.username || ''}
                            onChange={handleEditFormChange}
                            disabled={editLoading}
                            placeholder="Username"
                            required
                          />
                        </div>
                        <div className="form-group">
                          <label htmlFor="email">Email *</label>
                          <input
                            type="email"
                            id="email"
                            name="email"
                            value={editFormData.email || ''}
                            onChange={handleEditFormChange}
                            disabled={editLoading}
                            placeholder="Email address"
                            required
                          />
                        </div>
                      </div>

                      <div className="form-row">
                        <div className="form-group">
                          <label htmlFor="phone">Phone</label>
                          <input
                            type="tel"
                            id="phone"
                            name="phone"
                            value={editFormData.phone || ''}
                            onChange={handleEditFormChange}
                            disabled={editLoading}
                            placeholder={getEthiopianPhoneExample()}
                          />
                        </div>
                        <div className="form-group">
                          <label htmlFor="department">Department</label>
                          <input
                            type="text"
                            id="department"
                            name="department"
                            value={editFormData.department || ''}
                            onChange={handleEditFormChange}
                            disabled={editLoading}
                            placeholder="Department"
                          />
                        </div>
                      </div>
                    </div>
                  </div>

                  <div className="form-actions">
                    <button
                      type="button"
                      onClick={handleCancelEdit}
                      className="cancel-btn"
                      disabled={editLoading}
                    >
                      Cancel
                    </button>
                    <button
                      type="button"
                      onClick={handleSaveProfile}
                      className="save-btn"
                      disabled={editLoading}
                    >
                      {editLoading ? (
                        <>
                          <span className="loading-spinner"></span>
                          Saving...
                        </>
                      ) : (
                        'Save Changes'
                      )}
                    </button>
                  </div>
                    </div>
                  </div>
                </>
              )}
          </div>
        </div>
      )}
    </>
  );
};

export default UserProfile;
