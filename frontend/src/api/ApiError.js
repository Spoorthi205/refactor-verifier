// One error type for every API failure, so screens can show `error.message` without caring where it came from.
export class ApiError extends Error {
  constructor(message, status) {
    super(message);
    this.name = 'ApiError';
    this.status = status; // HTTP status, or 0 when the server could not be reached at all
  }
}
