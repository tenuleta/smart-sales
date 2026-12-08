/**
 * Ethiopian Phone Number Utilities
 * Handles formatting, validation, and normalization of Ethiopian phone numbers
 */

// Ethiopian mobile prefixes (after country code +251)
const ETHIOPIAN_MOBILE_PREFIXES = [
  '91', '92', '93', '94', '95', '96', '97', '98', '99', // Ethio Telecom
  '70', '71', '72', '73', '74', '75', '76', '77', '78', '79' // Safaricom
];

/**
 * Format phone number to Ethiopian standard (+251 XX XXX XXXX)
 * @param {string} phone - Raw phone number input
 * @returns {string} - Formatted phone number
 */
export const formatEthiopianPhone = (phone) => {
  if (!phone) return '';
  
  // Remove all non-digit characters
  const digits = phone.replace(/\D/g, '');
  
  // Handle different input formats
  let normalizedDigits = digits;
  
  // If starts with 251, remove it (we'll add +251 prefix)
  if (digits.startsWith('251')) {
    normalizedDigits = digits.substring(3);
  }
  // If starts with 0, remove it (Ethiopian local format)
  else if (digits.startsWith('0')) {
    normalizedDigits = digits.substring(1);
  }
  // If starts with +251, remove the +251
  else if (phone.startsWith('+251')) {
    normalizedDigits = phone.substring(4).replace(/\D/g, '');
  }
  
  // Should have 9 digits after country code
  if (normalizedDigits.length === 9) {
    // Format as +251 XX XXX XXXX
    return `+251 ${normalizedDigits.substring(0, 2)} ${normalizedDigits.substring(2, 5)} ${normalizedDigits.substring(5)}`;
  }
  
  // If not 9 digits, return with +251 prefix but unformatted
  if (normalizedDigits.length > 0) {
    return `+251 ${normalizedDigits}`;
  }
  
  return phone; // Return original if can't format
};

/**
 * Validate Ethiopian phone number
 * @param {string} phone - Phone number to validate
 * @returns {object} - {isValid: boolean, message: string}
 */
export const validateEthiopianPhone = (phone) => {
  if (!phone || phone.trim() === '') {
    return { isValid: true, message: '' }; // Optional field
  }
  
  // Remove all non-digit characters for validation
  const digits = phone.replace(/\D/g, '');
  let normalizedDigits = digits;
  
  // Handle different input formats
  if (digits.startsWith('251')) {
    normalizedDigits = digits.substring(3);
  } else if (digits.startsWith('0')) {
    normalizedDigits = digits.substring(1);
  }
  
  // Check if it has exactly 9 digits
  if (normalizedDigits.length !== 9) {
    return {
      isValid: false,
      message: 'Ethiopian phone number must have 9 digits after country code (+251)'
    };
  }
  
  // Check if it starts with valid Ethiopian mobile prefix
  const prefix = normalizedDigits.substring(0, 2);
  if (!ETHIOPIAN_MOBILE_PREFIXES.includes(prefix)) {
    return {
      isValid: false,
      message: 'Invalid Ethiopian mobile number prefix. Must start with 91-99 or 70-79'
    };
  }
  
  return { isValid: true, message: '' };
};

/**
 * Auto-format phone number as user types
 * @param {string} value - Current input value
 * @param {string} previousValue - Previous input value
 * @returns {string} - Formatted value
 */
export const autoFormatEthiopianPhone = (value, previousValue = '') => {
  if (!value) return '';
  
  // Remove all non-digit characters
  const digits = value.replace(/\D/g, '');
  
  // Handle different input scenarios
  let normalizedDigits = digits;
  
  // If user is typing and starts with 251, remove it
  if (digits.startsWith('251')) {
    normalizedDigits = digits.substring(3);
  }
  // If starts with 0, remove it
  else if (digits.startsWith('0')) {
    normalizedDigits = digits.substring(1);
  }
  
  // Limit to 9 digits max
  if (normalizedDigits.length > 9) {
    normalizedDigits = normalizedDigits.substring(0, 9);
  }
  
  // Format progressively as user types
  if (normalizedDigits.length === 0) {
    return '+251 ';
  } else if (normalizedDigits.length <= 2) {
    return `+251 ${normalizedDigits}`;
  } else if (normalizedDigits.length <= 5) {
    return `+251 ${normalizedDigits.substring(0, 2)} ${normalizedDigits.substring(2)}`;
  } else {
    return `+251 ${normalizedDigits.substring(0, 2)} ${normalizedDigits.substring(2, 5)} ${normalizedDigits.substring(5)}`;
  }
};

/**
 * Get clean phone number for storage (just digits with country code)
 * @param {string} phone - Formatted phone number
 * @returns {string} - Clean phone number (+251XXXXXXXXX)
 */
export const getCleanEthiopianPhone = (phone) => {
  if (!phone) return '';
  
  const digits = phone.replace(/\D/g, '');
  let normalizedDigits = digits;
  
  if (digits.startsWith('251')) {
    normalizedDigits = digits.substring(3);
  } else if (digits.startsWith('0')) {
    normalizedDigits = digits.substring(1);
  }
  
  if (normalizedDigits.length === 9) {
    return `+251${normalizedDigits}`;
  }
  
  return phone;
};

/**
 * Generate example Ethiopian phone numbers for placeholders
 */
export const ETHIOPIAN_PHONE_EXAMPLES = [
  '+251 91 123 4567',
  '+251 92 234 5678',
  '+251 70 345 6789',
  '+251 98 456 7890'
];

/**
 * Get random Ethiopian phone example
 * @returns {string} - Example phone number
 */
export const getEthiopianPhoneExample = () => {
  return ETHIOPIAN_PHONE_EXAMPLES[Math.floor(Math.random() * ETHIOPIAN_PHONE_EXAMPLES.length)];
};
