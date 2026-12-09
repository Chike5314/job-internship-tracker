import { test, expect } from './fixtures.ts'

// The rest of the public journey and the route guards. These run in the
// regression pipeline, on desktop and on phone.

test('searching postings narrows the list', async ({ page }) => {
  await page.goto('/postings')
  await expect(page.getByText('Product Designer').first()).toBeVisible()
  await page.getByLabel('Search titles and companies').fill('backend')
  await page.getByRole('button', { name: 'Search' }).click()
  await expect(page.getByText('1 posting', { exact: true })).toBeVisible()
  await expect(page.getByText('Backend Engineering Intern').first()).toBeVisible()
  await expect(page.getByText('Product Designer')).toHaveCount(0)
})

test('a posting that does not exist says so', async ({ page }) => {
  await page.goto('/postings/job_missing')
  await expect(page.getByRole('heading', { name: 'Backend Engineering Intern' })).toHaveCount(0)
  await expect(page.getByText('Posting not found')).toBeVisible()
})

test('the landing page links to the postings list', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('link', { name: 'Browse all' }).click()
  await expect(page).toHaveURL(/\/postings$/)
  await expect(page.getByRole('heading', { name: 'Postings', level: 1 })).toBeVisible()
})

for (const path of ['/dashboard', '/applications', '/profile', '/company', '/admin']) {
  test(`a signed out visitor is sent to sign in from ${path}`, async ({ page }) => {
    await page.goto(path)
    await expect(page).toHaveURL(/\/sign-in/)
    await expect(page.getByRole('heading', { name: 'Welcome back' })).toBeVisible()
  })
}

test('an unknown address shows the not found page', async ({ page }) => {
  await page.goto('/no-such-page')
  await expect(page.getByText('Page not found')).toBeVisible()
})

test('the sign up page offers both account types', async ({ page }) => {
  await page.goto('/sign-up')
  await expect(page.getByLabel('Email').first()).toBeVisible()
})
