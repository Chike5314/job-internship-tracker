import type { Page } from '@playwright/test'

// Must match VITE_COGNITO_USER_POOL_CLIENT_ID in playwright.config.ts.
const CLIENT_ID = 'e2etestclientid000000000000'

export type Role = 'applicant' | 'company' | 'admin'

export const users: Record<Role, { sub: string; email: string; name: string; group: string }> = {
  applicant: { sub: 'app_amara', email: 'amara.nwosu@example.com', name: 'Amara Nwosu', group: 'Applicants' },
  company: { sub: 'co_mountainview', email: 'hiring@mountainview.example.com', name: 'Mountainview Labs', group: 'Recruiters' },
  admin: { sub: 'admin_chike', email: 'admin@offerline.example.com', name: 'Platform Admin', group: 'Admins' },
}

function base64url(value: object): string {
  return Buffer.from(JSON.stringify(value)).toString('base64url')
}

// Amplify reads the tokens out of localStorage and decodes them without checking
// the signature, which only Cognito could produce. An unsigned token with the
// right claims is therefore a signed in session as far as the app can tell, and
// the mocked API never looks at it. Expiry is a day ahead, so Amplify never tries
// to refresh against a Cognito that is not there.
function token(claims: Record<string, unknown>): string {
  return `${base64url({ alg: 'none', typ: 'JWT' })}.${base64url(claims)}.e2e`
}

/** Starts the page signed in as one of the three roles, before any script runs. */
export async function signInAs(page: Page, role: Role) {
  const user = users[role]
  const now = Math.floor(Date.now() / 1000)
  const common = { sub: user.sub, iat: now, exp: now + 86_400, 'cognito:groups': [user.group] }
  const idToken = token({ ...common, email: user.email, name: user.name, 'cognito:username': user.sub, token_use: 'id', aud: CLIENT_ID })
  const accessToken = token({ ...common, username: user.sub, token_use: 'access', client_id: CLIENT_ID })
  const prefix = `CognitoIdentityServiceProvider.${CLIENT_ID}`
  const entries: Record<string, string> = {
    [`${prefix}.LastAuthUser`]: user.sub,
    [`${prefix}.${user.sub}.idToken`]: idToken,
    [`${prefix}.${user.sub}.accessToken`]: accessToken,
    [`${prefix}.${user.sub}.refreshToken`]: 'e2e-refresh-token',
    [`${prefix}.${user.sub}.clockDrift`]: '0',
  }
  // Runs in the browser; this config has no DOM types, hence the narrow cast.
  // Also runs in every frame, including a document preview from another origin,
  // where touching localStorage throws; only the app's own pages need it.
  await page.addInitScript((values) => {
    if ((globalThis as unknown as { location: { port: string } }).location.port !== '3000') return
    const storage = (globalThis as unknown as { localStorage: { setItem(key: string, value: string): void } }).localStorage
    for (const [key, value] of Object.entries(values)) storage.setItem(key, value)
  }, entries)
}
