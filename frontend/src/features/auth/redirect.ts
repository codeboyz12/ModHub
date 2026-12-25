const MAX_REDIRECT_LENGTH = 2048

function hasControlChar(value: string): boolean {
  for (let i = 0; i < value.length; i += 1) {
    const code = value.charCodeAt(i)
    if (code <= 0x1f || code === 0x7f) {
      return true
    }
  }
  return false
}

/**
 * Accepts only same-site relative paths matching docs/api/openapi.yaml: `^/(?![/\\])`.
 * Rejects absolute URLs, protocol-relative URLs (`//...`), backslash variants (`/\...`),
 * and ASCII control characters (`\u0000`-`\u001F`, `\u007F`) that browsers may strip.
 */
export function sanitizeRedirectTo(raw: unknown): string {
  if (typeof raw !== 'string' || raw.length === 0 || raw.length > MAX_REDIRECT_LENGTH) {
    return '/'
  }
  if (hasControlChar(raw)) {
    return '/'
  }
  if (!/^\/(?![/\\])/.test(raw)) {
    return '/'
  }
  return raw
}
