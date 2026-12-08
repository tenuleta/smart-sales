/**
 * Utility functions for formatting numbers and currency throughout the application
 */

/**
 * Format a number with comma separators
 * @param {number|string} number - The number to format
 * @param {number} decimals - Number of decimal places (default: 0)
 * @returns {string} Formatted number with commas
 */
export const formatNumber = (number, decimals = 0) => {
  if (number === null || number === undefined || number === '') {
    return '0';
  }
  
  const num = parseFloat(number);
  if (isNaN(num)) {
    return '0';
  }
  
  return new Intl.NumberFormat('en-US', {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals
  }).format(num);
};

/**
 * Format currency with comma separators and ETB symbol
 * @param {number|string} amount - The amount to format
 * @param {number} decimals - Number of decimal places (default: 2)
 * @returns {string} Formatted currency string
 */
export const formatCurrency = (amount, decimals = 2) => {
  if (amount === null || amount === undefined || amount === '') {
    return 'ETB 0.00';
  }
  
  const num = parseFloat(amount);
  if (isNaN(num)) {
    return 'ETB 0.00';
  }
  
  const formatted = new Intl.NumberFormat('en-US', {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals
  }).format(num);
  
  return `ETB ${formatted}`;
};

/**
 * Format percentage with proper decimal places
 * @param {number|string} percentage - The percentage to format
 * @param {number} decimals - Number of decimal places (default: 1)
 * @returns {string} Formatted percentage string
 */
export const formatPercentage = (percentage, decimals = 1) => {
  if (percentage === null || percentage === undefined || percentage === '') {
    return '0.0%';
  }
  
  const num = parseFloat(percentage);
  if (isNaN(num)) {
    return '0.0%';
  }
  
  return `${num.toFixed(decimals)}%`;
};

/**
 * Format quantity with unit and comma separators
 * @param {number|string} quantity - The quantity to format
 * @param {string} unit - The unit (e.g., 'CTN', 'PCS')
 * @returns {string} Formatted quantity string
 */
export const formatQuantity = (quantity, unit = '') => {
  if (quantity === null || quantity === undefined || quantity === '') {
    return unit ? `0 ${unit}` : '0';
  }
  
  const num = parseFloat(quantity);
  if (isNaN(num)) {
    return unit ? `0 ${unit}` : '0';
  }
  
  const formatted = formatNumber(num, 0);
  return unit ? `${formatted} ${unit}` : formatted;
};

/**
 * Format date to a readable string
 * @param {string|Date} date - The date to format
 * @returns {string} Formatted date string
 */
export const formatDate = (date) => {
  if (!date) return 'N/A';
  
  try {
    const dateObj = new Date(date);
    if (isNaN(dateObj.getTime())) return 'Invalid Date';
    
    return dateObj.toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric'
    });
  } catch (error) {
    return 'Invalid Date';
  }
};

/**
 * Format datetime to a readable string
 * @param {string|Date} datetime - The datetime to format
 * @returns {string} Formatted datetime string
 */
export const formatDateTime = (datetime) => {
  if (!datetime) return 'N/A';
  
  try {
    const dateObj = new Date(datetime);
    if (isNaN(dateObj.getTime())) return 'Invalid Date';
    
    return dateObj.toLocaleString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  } catch (error) {
    return 'Invalid Date';
  }
};

/**
 * Format large numbers with K, M, B suffixes
 * @param {number|string} number - The number to format
 * @param {number} decimals - Number of decimal places (default: 1)
 * @returns {string} Formatted number with suffix
 */
export const formatCompactNumber = (number, decimals = 1) => {
  if (number === null || number === undefined || number === '') {
    return '0';
  }
  
  const num = parseFloat(number);
  if (isNaN(num)) {
    return '0';
  }
  
  if (num >= 1000000000) {
    return `${(num / 1000000000).toFixed(decimals)}B`;
  } else if (num >= 1000000) {
    return `${(num / 1000000).toFixed(decimals)}M`;
  } else if (num >= 1000) {
    return `${(num / 1000).toFixed(decimals)}K`;
  }
  
  return formatNumber(num, 0);
};
