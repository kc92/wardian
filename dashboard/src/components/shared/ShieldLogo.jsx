/**
 * ShieldLogo Component
 * Wardian brand logo - shield emoji with configurable size
 */

import React from 'react';
import PropTypes from 'prop-types';

const ShieldLogo = ({ size = 40, className = '' }) => {
  return (
    <span
      className={`inline-block ${className}`}
      style={{ fontSize: `${size}px`, lineHeight: 1 }}
      role="img"
      aria-label="Wardian Shield Logo"
    >
      🛡️
    </span>
  );
};

ShieldLogo.propTypes = {
  size: PropTypes.number,
  className: PropTypes.string,
};

export default ShieldLogo;
