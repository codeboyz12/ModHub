// @vitest-environment node
import { build } from 'vite'
import { expect, it } from 'vitest'

it('builds media queries that Safari before 16.4 can read', async () => {
  const result = await build({ logLevel: 'silent', build: { write: false } })
  const css = [result]
    .flat()
    .flatMap((bundle) => ('output' in bundle ? bundle.output : []))
    .flatMap((file) =>
      file.type === 'asset' && file.fileName.endsWith('.css') ? [String(file.source)] : [],
    )
    .join('\n')

  expect(css).toContain('min-width:768px')
  expect(css).not.toMatch(/(?:width|height)\s*[<>]/)
}, 30_000)
