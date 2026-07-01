import React from 'react';
import { Check, Shield, AlertTriangle, Info } from 'lucide-react';

/**
 * Tolerance Level Selector Component
 *
 * Visual card-based selector for choosing profanity filtering tolerance level.
 * Shows clear examples and recommendations for each level.
 */
const ToleranceLevelSelector = ({ selected, onChange, gameType, disabled = false }) => {
  const toleranceLevels = [
    {
      id: 'strict',
      name: 'Strict',
      icon: Shield,
      color: 'blue',
      description: 'Family-friendly - blocks all profanity',
      details: [
        'Blocks all profanity (mild, strong, and slurs)',
        'Best for all-ages communities',
        'Recommended for Minecraft servers',
        'Blocks: damn, ass, f-word, slurs'
      ],
      examples: {
        blocked: ['damn', 'hell', 'wtf', 'shit', 'fuck', 'n-word'],
        allowed: ['heck', 'darn', 'shoot', 'frick']
      },
      recommended: ['minecraft', 'discord']
    },
    {
      id: 'moderate',
      name: 'Moderate',
      icon: AlertTriangle,
      color: 'yellow',
      description: 'Balanced - allows mild profanity',
      details: [
        'Allows mild profanity (damn, ass, hell)',
        'Blocks strong profanity and slurs',
        'Best for mature teen communities',
        'Recommended for Rust and Zomboid'
      ],
      examples: {
        blocked: ['shit', 'fuck', 'bitch', 'n-word'],
        allowed: ['damn', 'ass', 'hell', 'wtf', 'dick']
      },
      recommended: ['rust', 'zomboid', 'gmod', 'fivem']
    },
    {
      id: 'lenient',
      name: 'Lenient',
      icon: Info,
      color: 'orange',
      description: 'Minimal - only blocks slurs',
      details: [
        'Allows mild and strong profanity',
        'Only blocks hate speech and slurs',
        'Best for mature adult communities',
        'Use with caution'
      ],
      examples: {
        blocked: ['n-word', 'f-slur', 'kys', 'hate speech'],
        allowed: ['damn', 'shit', 'fuck', 'bitch', 'ass']
      },
      recommended: []
    }
  ];

  const colorClasses = {
    blue: {
      border: 'border-blue-500',
      bg: 'bg-blue-50',
      text: 'text-blue-700',
      icon: 'text-blue-600',
      hover: 'hover:border-blue-600',
      selected: 'ring-2 ring-blue-500 shadow-lg'
    },
    yellow: {
      border: 'border-yellow-500',
      bg: 'bg-yellow-50',
      text: 'text-yellow-700',
      icon: 'text-yellow-600',
      hover: 'hover:border-yellow-600',
      selected: 'ring-2 ring-yellow-500 shadow-lg'
    },
    orange: {
      border: 'border-orange-500',
      bg: 'bg-orange-50',
      text: 'text-orange-700',
      icon: 'text-orange-600',
      hover: 'hover:border-orange-600',
      selected: 'ring-2 ring-orange-500 shadow-lg'
    }
  };

  const isRecommended = (level) => {
    return gameType && level.recommended.includes(gameType.toLowerCase());
  };

  return (
    <div className="space-y-4">
      <div>
        <h3 className="text-lg font-semibold text-gray-900 mb-2">
          Tolerance Level
        </h3>
        <p className="text-sm text-gray-600">
          Choose how strictly you want to filter profanity
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {toleranceLevels.map((level) => {
          const Icon = level.icon;
          const colors = colorClasses[level.color];
          const isSelected = selected === level.id;
          const recommended = isRecommended(level);

          return (
            <button
              key={level.id}
              type="button"
              onClick={() => !disabled && onChange(level.id)}
              disabled={disabled}
              className={`
                relative p-4 rounded-lg border-2 text-left transition-all
                ${colors.border} ${isSelected ? colors.selected : 'border-gray-200'}
                ${!disabled && colors.hover}
                ${disabled ? 'opacity-50 cursor-not-allowed' : 'cursor-pointer'}
              `}
            >
              {/* Recommended Badge */}
              {recommended && (
                <div className="absolute -top-2 -right-2 bg-green-500 text-white text-xs font-bold px-2 py-1 rounded-full shadow-md">
                  Recommended
                </div>
              )}

              {/* Selected Checkmark */}
              {isSelected && (
                <div className="absolute top-2 right-2">
                  <Check className="w-5 h-5 text-green-600" />
                </div>
              )}

              {/* Icon and Title */}
              <div className="flex items-center gap-3 mb-3">
                <div className={`p-2 rounded-lg ${colors.bg}`}>
                  <Icon className={`w-6 h-6 ${colors.icon}`} />
                </div>
                <div>
                  <h4 className="font-semibold text-gray-900">{level.name}</h4>
                  <p className="text-xs text-gray-600">{level.description}</p>
                </div>
              </div>

              {/* Details */}
              <ul className="space-y-1 mb-3">
                {level.details.map((detail, idx) => (
                  <li key={idx} className="text-xs text-gray-700 flex items-start">
                    <span className="mr-1">•</span>
                    <span>{detail}</span>
                  </li>
                ))}
              </ul>

              {/* Examples */}
              <div className="space-y-2 pt-3 border-t border-gray-200">
                <div>
                  <p className="text-xs font-semibold text-red-600 mb-1">Blocks:</p>
                  <div className="flex flex-wrap gap-1">
                    {level.examples.blocked.slice(0, 4).map((word, idx) => (
                      <span key={idx} className="text-xs bg-red-100 text-red-700 px-2 py-0.5 rounded">
                        {word}
                      </span>
                    ))}
                  </div>
                </div>
                <div>
                  <p className="text-xs font-semibold text-green-600 mb-1">Allows:</p>
                  <div className="flex flex-wrap gap-1">
                    {level.examples.allowed.slice(0, 4).map((word, idx) => (
                      <span key={idx} className="text-xs bg-green-100 text-green-700 px-2 py-0.5 rounded">
                        {word}
                      </span>
                    ))}
                  </div>
                </div>
              </div>
            </button>
          );
        })}
      </div>

      {/* Game Type Recommendation Info */}
      {gameType && (
        <div className="bg-blue-50 border border-blue-200 rounded-lg p-3">
          <div className="flex items-start gap-2">
            <Info className="w-5 h-5 text-blue-600 flex-shrink-0 mt-0.5" />
            <div className="text-sm text-blue-800">
              <p className="font-semibold mb-1">Recommendation for {gameType}</p>
              <p>
                {toleranceLevels.find(l => isRecommended(l))?.name || 'Moderate'} tolerance
                is recommended for this game type based on typical community standards.
              </p>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default ToleranceLevelSelector;
