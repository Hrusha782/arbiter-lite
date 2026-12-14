import http from 'k6/http';
import { check, sleep } from 'k6';

const base = __ENV.BASE_URL || 'http://127.0.0.1:8080';
export const options = {
  stages: [
    { duration: '30s', target: 20 },
    { duration: '60s', target: 20 },
    { duration: '30s', target: 0 },
  ],
  thresholds: { http_req_failed: ['rate<0.01'], http_req_duration: ['p(95)<500'], checks: ['rate>0.99'] },
};

let chatId;
function post(path, body, name = path) {
  return http.post(base + path, JSON.stringify(body), {
    headers: { 'Content-Type': 'application/json' }, tags: { name }, timeout: '5s',
  });
}

export default function () {
  if (__ITER % 5 === 0) {
    check(http.get(`${base}/health`, { timeout: '5s' }), {
      'healthy': (r) => r.status === 200 && r.json('status') === 'ok',
    });
  } else if (__ITER % 5 === 1) {
    if (!chatId) {
      const created = post('/chats', { title: `k6 VU ${__VU}` });
      if (check(created, { 'chat created': (r) => r.status === 201 && Boolean(r.json('id')) })) {
        chatId = created.json('id');
      }
    }
    if (chatId) {
      check(post(`/chats/${chatId}/messages`, { content: 'Explain Python' }, '/chats/{chat_id}/messages'), {
        'assistant responded': (r) => r.status === 200 && r.json('assistant.route') === 'study',
      });
    }
  } else {
    check(post('/route', { request: 'Deploy Docker' }), {
      'routed': (r) => r.status === 200 && r.json('ok') === true,
    });
  }
  sleep(1);
}

export function handleSummary(data) {
  return { 'loadtest/results/summary.json': JSON.stringify(data, null, 2) + '\n' };
}
