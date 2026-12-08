import React, { useState, useEffect, useRef } from 'react';
import { useAuth } from '../contexts/AuthContext';
import { Bell } from 'lucide-react';
import './NotificationBell.css';

const NotificationBell = () => {
  const [notifications, setNotifications] = useState([]);
  const [isOpen, setIsOpen] = useState(false);
  const [unreadCount, setUnreadCount] = useState(0);
  const dropdownRef = useRef(null);
  const { api, user } = useAuth();

  // Close dropdown when clicking outside
  useEffect(() => {
    const handleClickOutside = (event) => {
      if (dropdownRef.current && !dropdownRef.current.contains(event.target)) {
        setIsOpen(false);
      }
    };

    document.addEventListener('mousedown', handleClickOutside);
    return () => {
      document.removeEventListener('mousedown', handleClickOutside);
    };
  }, []);

  // Fetch notifications
  const fetchNotifications = async () => {
    try {
      const response = await api.get('/api/notifications/');
      setNotifications(response.data.notifications || []);
      setUnreadCount(response.data.unread_count || 0);
    } catch (error) {
      console.error('Error fetching notifications:', error);
    }
  };

  // Poll for new notifications every 30 seconds
  useEffect(() => {
    if (user?.role?.name === 'manager' || user?.role?.name === 'admin') {
      fetchNotifications();
      const interval = setInterval(fetchNotifications, 30000);
      return () => clearInterval(interval);
    }
  }, [user]);

  // Mark notification as read
  const markAsRead = async (notificationId) => {
    try {
      await api.post(`/api/notifications/${notificationId}/read/`);
      setNotifications(notifications.map(n => 
        n.id === notificationId ? { ...n, is_read: true } : n
      ));
      setUnreadCount(Math.max(0, unreadCount - 1));
    } catch (error) {
      console.error('Error marking notification as read:', error);
    }
  };

  // Mark all as read
  const markAllAsRead = async () => {
    try {
      await api.post('/api/notifications/mark-all-read/');
      setNotifications(notifications.map(n => ({ ...n, is_read: true })));
      setUnreadCount(0);
    } catch (error) {
      console.error('Error marking all notifications as read:', error);
    }
  };

  // Format time ago
  const timeAgo = (dateString) => {
    const now = new Date();
    const date = new Date(dateString);
    const diffInSeconds = Math.floor((now - date) / 1000);

    if (diffInSeconds < 60) return 'Just now';
    if (diffInSeconds < 3600) return `${Math.floor(diffInSeconds / 60)}m ago`;
    if (diffInSeconds < 86400) return `${Math.floor(diffInSeconds / 3600)}h ago`;
    return `${Math.floor(diffInSeconds / 86400)}d ago`;
  };

  // Don't show notification bell for salespersons
  if (!user?.role || user.role.name === 'salesperson') {
    return null;
  }

  return (
    <div className="notification-bell" ref={dropdownRef}>
      <button 
        className="bell-button"
        onClick={() => setIsOpen(!isOpen)}
      >
        <Bell size={20} />
        {unreadCount > 0 && (
          <span className="notification-badge">{unreadCount}</span>
        )}
      </button>

      {isOpen && (
        <div className="notification-dropdown">
          <div className="notification-header">
            <h3>Notifications</h3>
            {unreadCount > 0 && (
              <button 
                className="mark-all-read"
                onClick={markAllAsRead}
              >
                Mark all read
              </button>
            )}
          </div>

          <div className="notification-list">
            {notifications.length === 0 ? (
              <div className="no-notifications">
                <Bell size={24} />
                <p>No notifications yet</p>
              </div>
            ) : (
              <div className="notification-columns">
                {/* Unread Notifications Section */}
                <div className="notification-section unread-section">
                  <div className="notification-section-header">
                    <h4>Unread ({notifications.filter(n => !n.is_read).length})</h4>
                  </div>
                  <div className="notification-section-content">
                    {notifications.filter(n => !n.is_read).length === 0 ? (
                      <div className="empty-section">
                        <p>No unread notifications</p>
                      </div>
                    ) : (
                      notifications
                        .filter(n => !n.is_read)
                        .slice(0, 5)
                        .map(notification => (
                          <div
                            key={notification.id}
                            className="notification-item unread"
                            onClick={() => markAsRead(notification.id)}
                          >
                            <div className="notification-content">
                              <div className="notification-title">
                                {notification.title}
                              </div>
                              <div className="notification-message">
                                {notification.message}
                              </div>
                              <div className="notification-time">
                                {timeAgo(notification.created_at)}
                              </div>
                            </div>
                            <div className="unread-indicator"></div>
                          </div>
                        ))
                    )}
                  </div>
                </div>

                {/* Read Notifications Section */}
                <div className="notification-section read-section">
                  <div className="notification-section-header">
                    <h4>Read ({notifications.filter(n => n.is_read).length})</h4>
                  </div>
                  <div className="notification-section-content">
                    {notifications.filter(n => n.is_read).length === 0 ? (
                      <div className="empty-section">
                        <p>No read notifications</p>
                      </div>
                    ) : (
                      notifications
                        .filter(n => n.is_read)
                        .slice(0, 5)
                        .map(notification => (
                          <div
                            key={notification.id}
                            className="notification-item read"
                          >
                            <div className="notification-content">
                              <div className="notification-title">
                                {notification.title}
                              </div>
                              <div className="notification-message">
                                {notification.message}
                              </div>
                              <div className="notification-time">
                                {timeAgo(notification.created_at)}
                              </div>
                            </div>
                          </div>
                        ))
                    )}
                  </div>
                </div>
              </div>
            )}
          </div>

          {(notifications.filter(n => !n.is_read).length > 5 || notifications.filter(n => n.is_read).length > 5) && (
            <div className="notification-footer">
              <button className="view-all">View all notifications</button>
            </div>
          )}
        </div>
      )}
    </div>
  );
};

export default NotificationBell;
