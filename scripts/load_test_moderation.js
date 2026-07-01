/**
 * k6 Load Test Script for AI Moderator - /v1/moderate Endpoint
 *
 * This script tests the moderation endpoint under various load conditions
 * with different message types (clean, spam, toxic).
 *
 * Test Profile:
 * - Ramp: 10 → 50 → 100 concurrent users
 * - Duration: 8 minutes total
 * - Thresholds: p50<1s, p95<2s, errors<1%
 *
 * Installation:
 *   Download k6 from https://k6.io/docs/get-started/installation/
 *
 * Usage:
 *   k6 run scripts/load_test_moderation.js
 *
 * With custom options:
 *   k6 run --vus 50 --duration 5m scripts/load_test_moderation.js
 */

import http from 'k6/http';
import { check, sleep } from 'k6';
import { Rate, Trend } from 'k6/metrics';

// Custom metrics
const errorRate = new Rate('errors');
const moderationDuration = new Trend('moderation_duration');

// Configuration
const API_BASE_URL = __ENV.API_BASE_URL || 'http://localhost:8000';
const API_KEY = __ENV.API_KEY || 'sk_test_growth_key_98765432109876543210';

// Test configuration
export const options = {
  stages: [
    { duration: '2m', target: 10 },   // Ramp up to 10 users
    { duration: '2m', target: 50 },   // Ramp up to 50 users
    { duration: '2m', target: 100 },  // Ramp up to 100 users
    { duration: '2m', target: 0 },    // Ramp down to 0 users
  ],
  thresholds: {
    'http_req_duration': ['p(50)<1000', 'p(95)<2000'],  // 50th percentile < 1s, 95th < 2s
    'http_req_failed': ['rate<0.01'],                   // Error rate < 1%
    'errors': ['rate<0.01'],                            // Custom error rate < 1%
    'moderation_duration': ['p(95)<2000'],              // 95% of moderations complete in 2s
  },
  // Graceful shutdown
  teardownTimeout: '30s',
};

// Test data: Various message types
const messageTypes = {
  clean: [
    'Hello everyone! How is your day going?',
    'Good game everyone, well played!',
    'Anyone want to team up for the next match?',
    'Thanks for the help earlier!',
    'What\'s the best strategy for this level?',
    'Nice work team!',
    'gg wp',
    'Looking for a guild to join',
    'When is the next event?',
    'Can someone explain this quest?',
  ],
  spam: [
    'BUY CHEAP ITEMS AT GAMESHOP.COM NOW!!!',
    'CLICK HERE FOR FREE DIAMONDS http://scam.com',
    'VISIT MY CHANNEL VISIT MY CHANNEL VISIT MY CHANNEL',
    '$$$ MAKE MONEY FAST $$$',
    'Check out my YouTube!!! Subscribe!!! Like!!!',
    'GET FREE ROBUX AT FREEROBUX.SCAM',
    'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA',
    'FREE GIVEAWAY!!! CLICK LINK IN BIO!!!',
    'JOIN MY DISCORD SERVER discord.gg/spam',
    '100% FREE NO SCAM VISIT WEBSITE.COM',
  ],
  toxic: [
    'You are so bad at this game, uninstall now',
    'Get out of here noob, we don\'t want you',
    'I hope you lose every match forever',
    'Trash player, go back to tutorial',
    'Your team is garbage',
    'Imagine being this terrible lol',
    'You suck so much it\'s embarrassing',
    'Worst player I\'ve ever seen',
    'Delete your account already',
    'Stop playing, you\'re ruining the game',
  ],
  profanity: [
    'What the f*** was that?',
    'This s*** is so annoying',
    'You\'re a f***ing idiot',
    'Holy s***, that was crazy',
    'F*** this game',
    'This is bulls***',
    'd***head move right there',
    'What the hell is wrong with you',
    'Get the f*** out of here',
    'You\'re such a b****',
  ],
};

// Player pool (simulating 50 different players)
const playerPool = [];
for (let i = 0; i < 50; i++) {
  playerPool.push({
    uuid: `${generateUUID()}`,
    name: `Player${i + 1}`,
  });
}

/**
 * Generate a random UUID v4
 */
function generateUUID() {
  return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, function(c) {
    const r = Math.random() * 16 | 0;
    const v = c === 'x' ? r : (r & 0x3 | 0x8);
    return v.toString(16);
  });
}

/**
 * Get a random message from a category with weighted distribution
 * Distribution: clean (60%), spam (20%), toxic (15%), profanity (5%)
 */
function getRandomMessage() {
  const rand = Math.random();
  let category;

  if (rand < 0.60) {
    category = 'clean';
  } else if (rand < 0.80) {
    category = 'spam';
  } else if (rand < 0.95) {
    category = 'toxic';
  } else {
    category = 'profanity';
  }

  const messages = messageTypes[category];
  const message = messages[Math.floor(Math.random() * messages.length)];

  return { message, category };
}

/**
 * Get a random player from the pool
 */
function getRandomPlayer() {
  return playerPool[Math.floor(Math.random() * playerPool.length)];
}

/**
 * Main test function - executes for each virtual user iteration
 */
export default function() {
  const player = getRandomPlayer();
  const { message, category } = getRandomMessage();

  const payload = JSON.stringify({
    message: message,
    player: {
      uuid: player.uuid,
      name: player.name,
    },
    context: {
      server_id: 'load-test-server',
      channel: 'global',
      warnings_count: Math.floor(Math.random() * 3),
      mutes_count: Math.floor(Math.random() * 2),
      kicks_count: Math.floor(Math.random() * 1),
    },
    timestamp: new Date().toISOString(),
  });

  const params = {
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${API_KEY}`,
    },
    tags: {
      endpoint: 'moderate',
      message_category: category,
    },
  };

  const startTime = new Date();
  const response = http.post(`${API_BASE_URL}/v1/moderate`, payload, params);
  const duration = new Date() - startTime;

  // Record custom metrics
  moderationDuration.add(duration);

  // Check response
  const success = check(response, {
    'status is 200': (r) => r.status === 200,
    'response has action': (r) => {
      try {
        const body = JSON.parse(r.body);
        return body.action !== undefined;
      } catch (e) {
        return false;
      }
    },
    'response time < 3s': (r) => r.timings.duration < 3000,
    'has metadata': (r) => {
      try {
        const body = JSON.parse(r.body);
        return body.metadata !== undefined;
      } catch (e) {
        return false;
      }
    },
  });

  // Record errors
  errorRate.add(!success);

  if (!success) {
    console.error(`Request failed: ${response.status} - ${response.body.substring(0, 100)}`);
  }

  // Log sample responses (only 5% of requests to avoid spam)
  if (Math.random() < 0.05) {
    try {
      const body = JSON.parse(response.body);
      console.log(`[${category}] Message: "${message.substring(0, 40)}..." -> Action: ${body.action}, Severity: ${body.severity}, Confidence: ${body.confidence}`);
    } catch (e) {
      // Ignore parse errors in logs
    }
  }

  // Realistic think time between requests (0.5-2 seconds)
  sleep(Math.random() * 1.5 + 0.5);
}

/**
 * Setup function - runs once before the test
 */
export function setup() {
  console.log('='.repeat(60));
  console.log('Starting AI Moderator Load Test');
  console.log('='.repeat(60));
  console.log(`API Base URL: ${API_BASE_URL}`);
  console.log(`Test Duration: 8 minutes`);
  console.log(`Virtual Users: 10 -> 50 -> 100 -> 0`);
  console.log(`Message Distribution: Clean 60%, Spam 20%, Toxic 15%, Profanity 5%`);
  console.log('='.repeat(60));

  // Test API connectivity
  const healthCheck = http.get(`${API_BASE_URL}/health`);
  if (healthCheck.status !== 200) {
    throw new Error(`API health check failed: ${healthCheck.status} - ${healthCheck.body}`);
  }
  console.log('API health check: PASSED');
  console.log('='.repeat(60));
}

/**
 * Teardown function - runs once after the test
 */
export function teardown(data) {
  console.log('='.repeat(60));
  console.log('Load Test Complete');
  console.log('='.repeat(60));
  console.log('Check the summary above for detailed metrics.');
  console.log('='.repeat(60));
}

/**
 * Handle test summary for reporting
 */
export function handleSummary(data) {
  const summary = {
    'test_start': data.state.testRunDurationMs,
    'requests_total': data.metrics.http_reqs.values.count,
    'requests_failed': data.metrics.http_req_failed.values.rate * 100,
    'request_duration_p50': data.metrics.http_req_duration.values['p(50)'],
    'request_duration_p95': data.metrics.http_req_duration.values['p(95)'],
    'request_duration_p99': data.metrics.http_req_duration.values['p(99)'],
    'error_rate': data.metrics.errors ? data.metrics.errors.values.rate * 100 : 0,
  };

  console.log('\n' + '='.repeat(60));
  console.log('LOAD TEST SUMMARY');
  console.log('='.repeat(60));
  console.log(`Total Requests: ${summary.requests_total}`);
  console.log(`Failed Requests: ${summary.requests_failed.toFixed(2)}%`);
  console.log(`Response Time (p50): ${summary.request_duration_p50.toFixed(0)}ms`);
  console.log(`Response Time (p95): ${summary.request_duration_p95.toFixed(0)}ms`);
  console.log(`Response Time (p99): ${summary.request_duration_p99.toFixed(0)}ms`);
  console.log(`Error Rate: ${summary.error_rate.toFixed(2)}%`);
  console.log('='.repeat(60));

  // Check if thresholds passed
  let thresholdsPassed = true;
  if (summary.request_duration_p50 >= 1000) {
    console.log('WARNING: p50 response time >= 1s');
    thresholdsPassed = false;
  }
  if (summary.request_duration_p95 >= 2000) {
    console.log('WARNING: p95 response time >= 2s');
    thresholdsPassed = false;
  }
  if (summary.error_rate >= 1.0) {
    console.log('WARNING: Error rate >= 1%');
    thresholdsPassed = false;
  }

  if (thresholdsPassed) {
    console.log('✓ All thresholds PASSED');
  } else {
    console.log('✗ Some thresholds FAILED');
  }
  console.log('='.repeat(60));

  return {
    'stdout': JSON.stringify(summary, null, 2),
  };
}
