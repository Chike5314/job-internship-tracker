import { test, expect } from './fixtures.ts'

// One critical path per public area. Tagged @smoke, so the smoke and sanity
// pipeline runs exactly these on every pull request into dev.

test('the landing page loads @smoke', async ({ page, pageErrors }) => {
  await page.goto('/')
  await expect(page.getByRole('heading', { level: 1 })).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Open right now' })).toBeVisible()
  expect(pageErrors).toEqual([])
})

test('an anonymous visitor can browse postings @smoke', async ({ page, pageErrors }) => {
  await page.goto('/postings')
  await expect(page.getByRole('heading', { name: 'Postings', level: 1 })).toBeVisible()
  await expect(page.getByText('Backend Engineering Intern').first()).toBeVisible()
  await expect(page.getByText('Product Designer').first()).toBeVisible()
  expect(pageErrors).toEqual([])
})

test('a posting opens on its own page @smoke', async ({ page, pageErrors }) => {
  await page.goto('/postings/job_backend')
  await expect(page.getByRole('heading', { name: 'Backend Engineering Intern', level: 1 })).toBeVisible()
  await expect(page.getByText('Mountainview Labs').first()).toBeVisible()
  expect(pageErrors).toEqual([])
})

test('the sign in form renders @smoke', async ({ page, pageErrors }) => {
  await page.goto('/sign-in')
  await expect(page.getByRole('heading', { name: 'Welcome back' })).toBeVisible()
  await expect(page.getByLabel('Email')).toBeVisible()
  await expect(page.getByRole('textbox', { name: 'Password' })).toBeVisible()
  expect(pageErrors).toEqual([])
})
