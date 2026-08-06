import http from 'k6/http';
import { check, sleep } from 'k6';

const SCORING_API_URL = __ENV.SCORING_API_URL || 'http://localhost:8001';
const API_KEY = __ENV.API_KEY || 'dev-local-key';

export const options = {
  stages: [
    { duration: '10s', target: 20 },
    { duration: '20s', target: 50 },
    { duration: '10s', target: 0 },
  ],
  thresholds: {
    http_req_duration: ['p(95)<500'],
    http_req_failed: ['rate<0.01'],
  },
};

export default function () {
  const playerId = `k6_player_${__VU}_${__ITER}`;
  const payload = JSON.stringify({
    player_id: playerId,
    event_type: 'BET_PLACED',
    payload: {
      device_fingerprint: `fp_k6_${__VU}`,
      amount: Math.random() * 100,
    },
  });

  const res = http.post(`${SCORING_API_URL}/api/v1/events`, payload, {
    headers: { 'Content-Type': 'application/json', 'X-Api-Key': API_KEY },
  });

  check(res, {
    'status is 202': (r) => r.status === 202,
    'has score': (r) => JSON.parse(r.body).score !== undefined,
  });

  sleep(0.1);
}
