/**
 * GameIcon Component
 *
 * Displays game-specific icons for the 6 supported platforms.
 * Used throughout the dashboard to visually identify servers by game type.
 */

import React from 'react';
import PropTypes from 'prop-types';

const gameIcons = {
  minecraft: '⛏️',
  rust: '🦀',
  gmod: '🎮',
  fivem: '🚗',
  discord: '💬',
  zomboid: '🧟‍♂️'
};

const gameNames = {
  minecraft: 'Minecraft',
  rust: 'Rust',
  gmod: "Garry's Mod",
  fivem: 'FiveM',
  discord: 'Discord',
  zomboid: 'Project Zomboid'
};

const GameIcon = ({ game, size = 'md', className = '', showTooltip = true }) => {
  const icon = gameIcons[game] || '🎮';
  const name = gameNames[game] || 'Unknown Game';

  const sizeClasses = {
    xs: 'text-sm',
    sm: 'text-base',
    md: 'text-2xl',
    lg: 'text-4xl',
    xl: 'text-6xl'
  };

  const sizeClass = sizeClasses[size] || sizeClasses.md;

  return (
    <span
      className={`inline-block ${sizeClass} ${className}`}
      title={showTooltip ? name : ''}
      role="img"
      aria-label={name}
    >
      {icon}
    </span>
  );
};

GameIcon.propTypes = {
  game: PropTypes.oneOf(['minecraft', 'rust', 'gmod', 'fivem', 'discord', 'zomboid']).isRequired,
  size: PropTypes.oneOf(['xs', 'sm', 'md', 'lg', 'xl']),
  className: PropTypes.string,
  showTooltip: PropTypes.bool
};

export default GameIcon;
