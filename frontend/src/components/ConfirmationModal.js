import React from 'react';
import './ConfirmationModal.css';

const ConfirmationModal = ({
  isOpen,
  onClose,
  onConfirm,
  title = "Confirm Action",
  message = "Are you sure you want to proceed?",
  confirmText = "Confirm",
  cancelText = "Cancel",
  type = "default" // 'default', 'danger', 'warning', 'success'
}) => {
  if (!isOpen) return null;

  const handleOverlayClick = (e) => {
    if (e.target === e.currentTarget) {
      onClose();
    }
  };

  const handleConfirm = () => {
    onConfirm();
    onClose();
  };

  return (
    <div className="confirmation-modal-overlay" onClick={handleOverlayClick}>
      <div className="confirmation-modal">
        <div className="confirmation-modal-header">
          <h3 className={`confirmation-title ${type}`}>{title}</h3>
          <button className="confirmation-close-btn" onClick={onClose}>
            ×
          </button>
        </div>
        
        <div className="confirmation-modal-body">
          <div className={`confirmation-icon ${type}`}>
            {type === 'danger' && '⚠️'}
            {type === 'warning' && '⚠️'}
            {type === 'success' && '✅'}
            {type === 'default' && '❓'}
          </div>
          <p className="confirmation-message">{message}</p>
        </div>
        
        <div className="confirmation-modal-actions">
          <button
            className="confirmation-cancel-btn"
            onClick={onClose}
          >
            {cancelText}
          </button>
          <button
            className={`confirmation-confirm-btn ${type}`}
            onClick={handleConfirm}
          >
            {confirmText}
          </button>
        </div>
      </div>
    </div>
  );
};

export default ConfirmationModal;
