import React, { useState, useEffect } from 'react';
import { useAuth } from '../contexts/AuthContext';
import { Package, Filter } from 'lucide-react';
import './CategoryFilter.css';

const CategoryFilter = ({ 
  selectedCategory, 
  onCategoryChange, 
  showAllOption = true,
  showProductCounts = true,
  className = "",
  title = "Filter by Category"
}) => {
  const [categories, setCategories] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const { api } = useAuth();

  useEffect(() => {
    fetchCategories();
  }, []);

  const fetchCategories = async () => {
    try {
      setLoading(true);
      const endpoint = showProductCounts ? '/api/categories/with_counts/' : '/api/categories/';
      const response = await api.get(endpoint);
      setCategories(response.data);
      setError(null);
    } catch (err) {
      console.error('Error fetching categories:', err);
      setError('Failed to load categories');
    } finally {
      setLoading(false);
    }
  };

  const handleCategoryClick = (categoryId) => {
    if (onCategoryChange) {
      onCategoryChange(categoryId);
    }
  };

  if (loading) {
    return (
      <div className={`category-filter ${className}`}>
        <div className="filter-header">
          <Filter size={16} />
          <span>{title}</span>
        </div>
        <div className="loading-state">
          <div className="loading-spinner"></div>
          <span>Loading...</span>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className={`category-filter ${className}`}>
        <div className="filter-header">
          <Filter size={16} />
          <span>{title}</span>
        </div>
        <div className="error-state">
          <span>{error}</span>
        </div>
      </div>
    );
  }

  return (
    <div className={`category-filter ${className}`}>
      <div className="filter-header">
        <Filter size={16} />
        <span>{title}</span>
      </div>
      
      <div className="category-list">
        {showAllOption && (
          <button
            className={`category-item ${selectedCategory === '' || selectedCategory === null ? 'active' : ''}`}
            onClick={() => handleCategoryClick('')}
          >
            <div className="category-info">
              <Package size={14} />
              <span className="category-name">All Categories</span>
            </div>
            {showProductCounts && (
              <span className="product-count">
                {categories.reduce((total, cat) => total + (cat.products_count || 0), 0)}
              </span>
            )}
          </button>
        )}
        
        {categories.map((category) => (
          <button
            key={category.id}
            className={`category-item ${selectedCategory === category.id || selectedCategory === category.id.toString() ? 'active' : ''}`}
            onClick={() => handleCategoryClick(category.id)}
          >
            <div className="category-info">
              <Package size={14} />
              <span className="category-name">{category.name}</span>
            </div>
            {showProductCounts && (
              <span className="product-count">
                {category.products_count || 0}
              </span>
            )}
          </button>
        ))}
        
        {categories.length === 0 && (
          <div className="empty-state">
            <Package size={24} />
            <span>No categories found</span>
          </div>
        )}
      </div>
    </div>
  );
};

export default CategoryFilter;
