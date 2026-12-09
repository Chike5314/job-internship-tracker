import { test, expect } from './fixtures.ts'

// Signed in as Mountainview Labs, a verified company with two published
// postings, a draft, and two people applying to the backend internship.
test.use({ role: 'company' })

test('the overview shows the company its numbers @smoke', async ({ page, pageErrors }) => {
  await page.goto('/company')
  await expect(page.getByText('Welcome back, Mountainview Labs')).toBeVisible()
  await expect(page.getByText('Where everyone stands')).toBeVisible()
  expect(pageErrors).toEqual([])
})

test('postings lists published postings and drafts', async ({ page }) => {
  await page.goto('/company/postings')
  await expect(page.getByText('Backend Engineering Intern').first()).toBeVisible()
  await expect(page.getByText('Data Analyst').first()).toBeVisible()
  await expect(page.getByRole('link', { name: 'Continue editing' }).or(page.getByRole('button', { name: 'Continue editing' }))).toBeVisible()
})

test('the pipeline puts each applicant in their stage', async ({ page }) => {
  await page.goto('/company/postings/job_backend/pipeline')
  await expect(page.getByText('Diego Santos').first()).toBeVisible()
  await expect(page.getByText('Amara Nwosu').first()).toBeVisible()
  await expect(page.getByText('Not opened yet')).toBeVisible()
})

test('an application opens for review with its interview and next step', async ({ page, pageErrors }) => {
  await page.goto('/company/postings/job_backend/applications/appl_backend')
  await expect(page.getByText('amara.nwosu@example.com').first()).toBeVisible()
  await expect(page.getByRole('button', { name: 'Extend offer' })).toBeVisible()
  await expect(page.getByRole('button', { name: 'Mark complete' })).toBeVisible()
  expect(pageErrors).toEqual([])
})

test('interviews lists what is ahead', async ({ page }) => {
  await page.goto('/company/interviews')
  await expect(page.getByText('Amara Nwosu')).toBeVisible()
  await expect(page.getByText('Awaiting reply')).toBeVisible()
})

test('the applicants directory opens one person', async ({ page }) => {
  await page.goto('/company/applicants/app_amara')
  await expect(page.getByText('Furthest stage')).toBeVisible()
  await expect(page.getByText('Interview scheduled')).toBeVisible()
})

test('a company cannot open the admin app', async ({ page }) => {
  await page.goto('/admin')
  await expect(page).not.toHaveURL(/\/admin$/)
})
