import pricing from './config/pricing.json';

export function formatSeconds(seconds) {
  return seconds == null ? '-' : `${seconds.toFixed(1)} s`;
}

// Estimated cost in US dollars, from the prices in src/config/pricing.json (not from the API).
export function estimateCost(run) {
  const price = pricing.models[run.model] ?? pricing.default;
  return (
    (run.input_tokens * price.input_per_million + run.output_tokens * price.output_per_million) / 1_000_000
  );
}

export function formatCost(dollars) {
  return dollars < 0.01 ? `< $0.01 (about $${dollars.toFixed(5)})` : `$${dollars.toFixed(2)}`;
}

export function formatDate(iso) {
  return iso ? new Date(iso).toLocaleString() : '-';
}

// Contract limit: code and tests must each be under 20 KB (bytes, not characters).
export const MAX_BYTES = 20 * 1024;
export const byteLength = (text) => new TextEncoder().encode(text).length;

// Turns a list of objects into CSV text. Quotes every value so commas in labels cannot break columns.
export function toCsv(rows, columns) {
  const quote = (value) => `"${String(value ?? '').replaceAll('"', '""')}"`;
  const lines = rows.map((row) => columns.map((column) => quote(row[column])).join(','));
  return [columns.join(','), ...lines].join('\n');
}

export function downloadText(filename, text) {
  const url = URL.createObjectURL(new Blob([text], { type: 'text/csv' }));
  const link = document.createElement('a');
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
}
