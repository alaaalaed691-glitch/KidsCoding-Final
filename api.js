async function requestJson(path, { method = 'GET', body } = {}) {
  const res = await fetch(path, {
    method,
    headers: { 'Content-Type': 'application/json' },
    body: body ? JSON.stringify(body) : undefined,
  });

  const text = await res.text();
  let data;

  try {
    data = text ? JSON.parse(text) : {};
  } catch {
    data = { raw: text };
  }

  if (!res.ok) {
    const msg = data && data.error ? data.error : `HTTP ${res.status}`;
    const err = new Error(msg);
    err.status = res.status;
    err.data = data;
    throw err;
  }

  return data;
}

export const api = {
  register: (payload) => requestJson('/register', { method: 'POST', body: payload }),

  login: (payload) => requestJson('/login', { method: 'POST', body: payload }),

  getChallenges: () => requestJson('/challenges'),

  getChallenge: (id) => requestJson(`/challenges/${id}`),

  addChallenge: (payload) => requestJson('/add_challenge', { method: 'POST', body: payload }),

  updateChallenge: (id, payload) => requestJson(`/challenges/${id}`, { method: 'PUT', body: payload }),

  deleteChallenge: (id, payload) => requestJson(`/challenges/${id}`, { method: 'DELETE', body: payload }),

  submit: (payload) => requestJson('/submit', { method: 'POST', body: payload }),

  teacherListSubmissions: (payload) => requestJson('/teacher/submissions', { method: 'POST', body: payload }),
};