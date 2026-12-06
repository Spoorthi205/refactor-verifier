import { mockClient } from './mockClient.js';
import { realClient } from './realClient.js';

// One switch for the whole app: screens import `api` and never know which client they got.
export const USE_MOCK = import.meta.env.VITE_USE_MOCK === 'true';
export const api = USE_MOCK ? mockClient : realClient;
