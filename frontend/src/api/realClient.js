import { ApiError } from './ApiError.js';

const BASE = '/api';

// Every call goes through here so error handling is written once.
async function request(path, options) {
  let response;
  try {
    response = await fetch(BASE + path, options);
  } catch {
    // fetch only throws when no response came back at all (server down, network off).
    throw new ApiError('Cannot reach the backend. Is it running on port 8000?', 0);
  }
  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try {
      const body = await response.json();
      if (typeof body.detail === 'string') message = body.detail; // the contract: detail is a string
    } catch {
      // The body was not JSON; keep the generic message.
    }
    throw new ApiError(message, response.status);
  }
  return response.json();
}

export const realClient = {
  health: () => request('/health'),
  listSamples: () => request('/samples'),
  getSample: (name) => request(`/samples/${encodeURIComponent(name)}`),
  startRun: (body) =>
    request('/refactor', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    }),
  getRun: (id) => request(`/runs/${id}`),
  listRuns: (limit, offset) => request(`/runs?limit=${limit}&offset=${offset}`),
  getEvaluation: () => request('/evaluation'),
};
