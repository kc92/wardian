/**
 * GameBadge Component
 *
 * Color-coded badge showing game type with icon.
 * Each game has its own brand color for easy visual identification.
 */

import React from 'react';
import PropTypes from 'prop-types';
import GameIcon from './GameIcon';

const gameColors = {
  minecraft: {
    bg: 'bg-green-100',
    text: 'text-green-800',
    border: 'border-green-300',
    name: 'Minecraft'
  },
  rust: {
    bg: 'bg-orange-100',
    text: 'text-orange-800',
    border: 'border-orange-300',
    name: 'Rust'
  },
  gmod: {
    bg: 'bg-blue-100',
    text: 'text-blue-800',
    border: 'border-blue-300',
    name: "Garry's Mod"
  },
  fivem: {
    bg: 'bg-purple-100',
    text: 'text-purple-800',
    border: 'border-purple-300',
    name: 'FiveM'
  },
  discord: {
    bg: 'bg-indigo-100',
    text: 'text-indigo-800',
    border: 'border-indigo-300',
    name: 'Discord'
  },
  zomboid: {
    bg: 'bg-red-100',
    text: 'text-red-800',
    border: 'border-red-300',
    name: 'Project Zomboid'
  }
};

const GameBadge = ({ game, size = 'md', showIcon = true, showName = true, className = '' }) => {
  const colors = gameColors[game] || gameColors.minecraft;

  const sizeClasses = {
    sm: 'px-2 py-0.5 text-xs',
    md: 'px-2.5 py-1 text-sm',
    lg: 'px-3 py-1.5 text-base'
  };

  const sizeClass = sizeClasses[size] || sizeClasses.md;

  return (
    <span
      className={`
        inline-flex items-center gap-1.5 rounded-full border font-medium
        ${colors.bg} ${colors.text} ${colors.border}
        ${sizeClass}
        ${className}
      `}
    >
      {showIcon && <GameIcon game={game} size="xs" showTooltip={false} />}
      {showName && <span>{colors.name}</span>}
    </span>
  );
};

GameBadge.propTypes = {
  game: PropTypes.oneOf(['minecraft', 'rust', 'gmod', 'fivem', 'discord', 'zomboid']).isRequired,
  size: PropTypes.oneOf(['sm', 'md', 'lg']),
  showIcon: PropTypes.bool,
  showName: PropTypes.bool,
  className: PropTypes.string
};

export default GameBadge;
