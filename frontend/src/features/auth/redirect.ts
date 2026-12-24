const MAX_REDIRECT_LENGTH = 2048

/**
 * Accepts only same-site relative paths matching docs/api/openapi.yaml: `^/(?![/\\])`.
 * Rejects absolute URLs, protocol-relative URLs (`//...`), and backslash variants (`/\...`).
 */
export function sanitizeRedirectTo(raw: unknown): string {
  if (typeof raw !== 'string' || raw.length === 0 || raw.length > MAX_REDIRECT_LENGTH) {
    return '/'
  }
  if (!/^\/(?![/\\])/.test(raw)) {
    return '/'
  }
  return raw
}
