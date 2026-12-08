import React, { useState, useEffect } from 'react';
import { useAuth } from '../contexts/AuthContext';
import { ChevronDown } from 'lucide-react';
import './CategoryDropdown.css';

const CategoryDropdown = ({ 
  value, 
  onChange, 
  placeholder = "Select category", 
  required = false,
  disabled = false,
  className = "",
  name = "category"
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
      const response = await api.get('/api/categories/');
      setCategories(response.data);
      setError(null);
    } catch (err) {
      console.error('Error fetching categories:', err);
      setError('Failed to load categories');
    } finally {
      setLoading(false);
    }
  };

  const handleChange = (e) => {
    const selectedValue = e.target.value;
    if (onChange) {
      onChange(selectedValue);
    }
  };

  const selectedCategory = categories.find(cat => cat.id === parseInt(value));

  return (
    <div className={`category-dropdown ${className}`}>
      <div className="select-wrapper">
        <select
          name={name}
          value={value || ''}
          onChange={handleChange}
          required={required}
          disabled={disabled || loading}
          className={`category-select ${error ? 'error' : ''}`}
        >
          <option value="">
            {loading ? 'Loading categories...' : placeholder}
          </option>
          {categories.map((category) => (
            <option key={category.id} value={category.id}>
              {category.name}
            </option>
          ))}
        </select>
        <ChevronDown className="select-icon" size={16} />
      </div>
      
      {error && (
        <div className="error-message">
          {error}
        </div>
      )}
      
      {selectedCategory && selectedCategory.description && (
        <div className="category-description">
          {selectedCategory.description}
        </div>
      )}
    </div>
  );
};

export default CategoryDropdown;
