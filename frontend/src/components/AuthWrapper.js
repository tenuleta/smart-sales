import React, { useState } from 'react';
import Login from './Login';
import Register from './Register';
import './Customers.css'; // Import modal styles

const AuthWrapper = () => {
  const [showRegisterModal, setShowRegisterModal] = useState(false);

  const openRegisterModal = () => setShowRegisterModal(true);
  const closeRegisterModal = () => setShowRegisterModal(false);

  return (
    <>
      <Login onSwitchToRegister={openRegisterModal} />

      {/* Register Modal */}
      {showRegisterModal && (
        <div className="modal-overlay">
          <div className="modal">
            <div className="modal-header">
              <h3>Create Account</h3>
              <button className="close-btn" onClick={closeRegisterModal}>×</button>
            </div>
            <Register onSwitchToLogin={closeRegisterModal} isModal={true} />
          </div>
        </div>
      )}
    </>
  );
};

export default AuthWrapper;
