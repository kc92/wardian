/**
 * Player Profile Page (Placeholder)
 * View individual player statistics
 */

import Card from '../components/shared/Card';

const PlayerProfile = () => {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold text-gray-900">Player Profiles</h1>
        <p className="mt-2 text-gray-600">Search for player violations and history</p>
      </div>

      <Card title="Search Players">
        <div className="space-y-4">
          <input
            type="text"
            placeholder="Enter player UUID or username..."
            className="input"
          />
          <button className="btn btn-primary">Search</button>
        </div>
      </Card>

      <Card title="Recent Violators">
        <p className="text-center py-12 text-gray-400">
          Feature coming soon - search for a player above
        </p>
      </Card>
    </div>
  );
};

export default PlayerProfile;
