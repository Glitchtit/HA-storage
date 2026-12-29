/* The refusal reason of a failed write. Storage sends its reason as the
 * `detail` field of the error body; anything else (a 422 list, no response,
 * a blank string) falls back to the caller's generic wording. */

export function errorText(err, fallback) {
  const detail = err?.response?.data?.detail;
  return typeof detail === 'string' && detail.trim() ? detail : fallback;
}