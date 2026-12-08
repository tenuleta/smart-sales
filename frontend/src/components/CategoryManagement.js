import React, { useState, useEffect } from 'react';
import { useAuth } from '../contexts/AuthContext';
import { categoriesAPI } from '../api';
import { Plus, Edit, Trash2, Package, X, Check, AlertTriangle } from 'lucide-react';
import './CategoryManagement.css';

const CategoryManagement = () => {
  const [categories, setCategories] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [success, setSuccess] = useState(null);
  const [showForm, setShowForm] = useState(false);
  const [editingCategory, setEditingCategory] = useState(null);
  const [showDeleteConfirm, setShowDeleteConfirm] = useState(false);
  const [categoryToDelete, setCategoryToDelete] = useState(null);
  const { user, api } = useAuth();

  const [formData, setFormData] = useState({
    name: '',
    description: ''
  });

  useEffect(() => {
    fetchCategories();
  }, []);

  const fetchCategories = async () => {
    try {
      setLoading(true);
      const response = await api.get('/api/categories/with_counts/');
      setCategories(response.data);
      setError(null);
    } catch (err) {
      console.error('Error fetching categories:', err);
      setError('Failed to load categories');
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    
    if (!formData.name.trim()) {
      setError('Category name is required');
      return;
    }

    try {
      setLoading(true);
      
      if (editingCategory) {
        await api.put(`/api/categories/${editingCategory.id}/`, formData);
        setSuccess('Category updated successfully');
      } else {
        await api.post('/api/categories/', formData);
        setSuccess('Category created successfully');
      }
      
      await fetchCategories();
      handleCancel();
      setError(null);
    } catch (err) {
      console.error('Error saving category:', err);
      setError(err.response?.data?.error || 'Failed to save category');
    } finally {
      setLoading(false);
    }
  };

  const handleEdit = (category) => {
    setEditingCategory(category);
    setFormData({
      name: category.name,
      description: category.description || ''
    });
    setShowForm(true);
  };

  const handleDelete = (category) => {
    setCategoryToDelete(category);
    setShowDeleteConfirm(true);
  };

  const confirmDelete = async () => {
    try {
      setLoading(true);
      await api.delete(`/api/categories/${categoryToDelete.id}/`);
      setSuccess('Category deleted successfully');
      await fetchCategories();
      setError(null);
    } catch (err) {
      console.error('Error deleting category:', err);
      const errorMessage = err.response?.data?.message || 'Failed to delete category';
      setError(errorMessage);
    } finally {
      setLoading(false);
      setShowDeleteConfirm(false);
      setCategoryToDelete(null);
    }
  };

  const handleCancel = () => {
    setShowForm(false);
    setEditingCategory(null);
    setFormData({ name: '', description: '' });
    setError(null);
  };

  const handleChange = (e) => {
    setFormData({
      ...formData,
      [e.target.name]: e.target.value
    });
  };

  // Check if user has manager or admin role
  const canManageCategories = user?.role?.name === 'manager' || user?.role?.name === 'admin';

  if (loading && categories.length === 0) {
    return (
      <div className="category-management-container">
        <div className="loading-state">
          <div className="loading-spinner"></div>
          <p>Loading categories...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="category-management-container">
      <div className="category-header">
        <div className="header-left">
          <h2>Category Management</h2>
          <p>Manage product categories and organization</p>
        </div>
        {canManageCategories && (
          <button
            className="add-category-btn"
            onClick={() => setShowForm(true)}
            disabled={loading}
          >
            <Plus size={18} />
            Add Category
          </button>
        )}
      </div>

      {error && (
        <div className="alert alert-error">
          <AlertTriangle size={16} />
          {error}
        </div>
      )}

      {success && (
        <div className="alert alert-success">
          <Check size={16} />
          {success}
        </div>
      )}

      <div className="categories-content">
        <div className="categories-table-container">
          <table className="categories-table">
            <thead>
              <tr>
                <th>Name</th>
                <th>Description</th>
                <th>Products</th>
                <th>Created</th>
                {canManageCategories && <th>Actions</th>}
              </tr>
            </thead>
            <tbody>
              {categories.map((category) => (
                <tr key={category.id}>
                  <td>
                    <div className="category-name">
                      <Package size={16} />
                      {category.name}
                    </div>
                  </td>
                  <td>{category.description || '-'}</td>
                  <td>
                    <span className="products-count">
                      {category.products_count} products
                    </span>
                  </td>
                  <td>{new Date(category.created_at).toLocaleDateString()}</td>
                  {canManageCategories && (
                    <td>
                      <div className="action-buttons">
                        <button
                          className="edit-btn"
                          onClick={() => handleEdit(category)}
                          disabled={loading}
                        >
                          <Edit size={14} />
                        </button>
                        <button
                          className="delete-btn"
                          onClick={() => handleDelete(category)}
                          disabled={loading}
                        >
                          <Trash2 size={14} />
                        </button>
                      </div>
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>

          {categories.length === 0 && (
            <div className="empty-state">
              <Package size={48} />
              <h3>No Categories Found</h3>
              <p>Start by creating your first product category</p>
              {canManageCategories && (
                <button
                  className="add-category-btn"
                  onClick={() => setShowForm(true)}
                >
                  <Plus size={18} />
                  Add Category
                </button>
              )}
            </div>
          )}
        </div>
      </div>

      {/* Category Form Modal */}
      {showForm && (
        <div className="modal-overlay" onClick={handleCancel}>
          <div className="modal-content" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <h3>{editingCategory ? 'Edit Category' : 'Add New Category'}</h3>
              <button className="modal-close" onClick={handleCancel}>
                <X size={20} />
              </button>
            </div>
            
            <form onSubmit={handleSubmit} className="category-form">
              <div className="form-group">
                <label htmlFor="name">Category Name *</label>
                <input
                  type="text"
                  id="name"
                  name="name"
                  value={formData.name}
                  onChange={handleChange}
                  placeholder="Enter category name"
                  required
                  disabled={loading}
                />
              </div>

              <div className="form-group">
                <label htmlFor="description">Description</label>
                <textarea
                  id="description"
                  name="description"
                  value={formData.description}
                  onChange={handleChange}
                  placeholder="Enter category description (optional)"
                  rows="3"
                  disabled={loading}
                />
              </div>

              <div className="form-actions">
                <button
                  type="button"
                  className="cancel-btn"
                  onClick={handleCancel}
                  disabled={loading}
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="submit-btn"
                  disabled={loading}
                >
                  {loading ? (
                    <>
                      <span className="loading-spinner"></span>
                      {editingCategory ? 'Updating...' : 'Creating...'}
                    </>
                  ) : (
                    editingCategory ? 'Update Category' : 'Create Category'
                  )}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Delete Confirmation Modal */}
      {showDeleteConfirm && categoryToDelete && (
        <div className="modal-overlay" onClick={() => setShowDeleteConfirm(false)}>
          <div className="modal-content" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <h3>Confirm Delete</h3>
              <button className="modal-close" onClick={() => setShowDeleteConfirm(false)}>
                <X size={20} />
              </button>
            </div>
            
            <div className="confirm-content">
              <div className="confirm-icon">
                <AlertTriangle size={48} />
              </div>
              <h4>Delete Category "{categoryToDelete.name}"?</h4>
              <p>
                {categoryToDelete.products_count > 0 
                  ? `This category has ${categoryToDelete.products_count} products assigned to it. You cannot delete a category with products.`
                  : 'This action cannot be undone. Are you sure you want to delete this category?'
                }
              </p>
            </div>

            <div className="form-actions">
              <button
                type="button"
                className="cancel-btn"
                onClick={() => setShowDeleteConfirm(false)}
                disabled={loading}
              >
                Cancel
              </button>
              {categoryToDelete.products_count === 0 && (
                <button
                  type="button"
                  className="delete-btn"
                  onClick={confirmDelete}
                  disabled={loading}
                >
                  {loading ? (
                    <>
                      <span className="loading-spinner"></span>
                      Deleting...
                    </>
                  ) : (
                    'Delete Category'
                  )}
                </button>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default CategoryManagement;
