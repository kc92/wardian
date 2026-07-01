/**
 * Minecraft Grass Block Logo Component
 * Simple isometric grass block representing Wardian's Minecraft focus
 */

const GrassBlockLogo = ({ size = 64, className = "" }) => {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 100 100"
      className={className}
      xmlns="http://www.w3.org/2000/svg"
    >
      {/* Top face - Grass green */}
      <polygon
        points="50,20 85,38 50,56 15,38"
        fill="#5CB85C"
        stroke="#4CAF50"
        strokeWidth="1"
      />

      {/* Right face - Dirt brown */}
      <polygon
        points="50,56 85,38 85,70 50,88"
        fill="#8B4513"
        stroke="#7a3d10"
        strokeWidth="1"
      />

      {/* Left face - Darker dirt */}
      <polygon
        points="50,56 15,38 15,70 50,88"
        fill="#6b350e"
        stroke="#5c2c0c"
        strokeWidth="1"
      />

      {/* Grass texture details (optional decorative lines) */}
      <line x1="50" y1="20" x2="50" y2="28" stroke="#4CAF50" strokeWidth="0.5" opacity="0.6" />
      <line x1="42" y1="24" x2="42" y2="32" stroke="#4CAF50" strokeWidth="0.5" opacity="0.6" />
      <line x1="58" y1="24" x2="58" y2="32" stroke="#4CAF50" strokeWidth="0.5" opacity="0.6" />

      {/* Highlight on top to give depth */}
      <polygon
        points="50,20 68,30 50,40 32,30"
        fill="white"
        opacity="0.1"
      />
    </svg>
  );
};

export default GrassBlockLogo;
