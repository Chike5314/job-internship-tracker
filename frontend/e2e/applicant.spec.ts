import { test, expect } from './fixtures.ts'

// Signed in as Amara, an applicant with one interview waiting on her and one
// application the company has not opened yet (see data.ts).
test.use({ role: 'applicant' })

test('the dashboard greets the applicant and shows the interview waiting on her @smoke', async ({ page, pageErrors }) => {
  await page.goto('/dashboard')
  // The phone layout greets by time of day, so look for her name, not the words.
  await expect(page.getByText(/Amara/).first()).toBeVisible()
  // Desktop says "Confirm attendance", phone "Confirm"; both offer "Can't make it".
  await expect(page.getByRole('button', { name: "Can't make it" })).toBeVisible()
  expect(pageErrors).toEqual([])
})

test('my applications lists both and opens one', async ({ page }) => {
  await page.goto('/applications')
  await expect(page.getByText('Everything you have applied to')).toBeVisible()
  await expect(page.getByText('Backend Engineering Intern').first()).toBeVisible()
  await expect(page.getByText('Product Designer').first()).toBeVisible()

  await page.goto('/applications/appl_backend')
  await expect(page.getByText('Technical interview, round 1')).toBeVisible()
  await expect(page.getByText('Interview scheduled')).toBeVisible()
})

test('an application the company has not opened can still be edited', async ({ page }) => {
  await page.goto('/applications/appl_designer')
  await expect(page.getByRole('button', { name: 'Edit application' })).toBeVisible()
})

test('applying with a saved CV sends the application', async ({ page, pageErrors }) => {
  await page.goto('/postings/job_support/apply')
  await expect(page.getByText('Apply for Customer Support Associate')).toBeVisible()
  await page.getByRole('button', { name: 'Reuse an earlier CV' }).click()
  await page.getByText('Engineering CV').first().click()
  await expect(page.getByText('Engineering CV').first()).toBeVisible()

  const sent = page.waitForRequest((request) => request.method() === 'POST' && request.url().endsWith('/applications'))
  await page.getByRole('button', { name: 'Send application' }).click()
  const body = (await sent).postDataJSON() as { jobId: string }
  expect(body.jobId).toBe('job_support')

  await expect(page.getByRole('heading', { name: 'Application sent to Mountainview Labs' })).toBeVisible()
  expect(pageErrors).toEqual([])
})

test('a posting already applied to sends the applicant to that application', async ({ page }) => {
  await page.goto('/postings/job_designer/apply')
  await expect(page.getByText('You already applied to this posting')).toBeVisible()
})

test('the profile shows what the applicant saved', async ({ page }) => {
  await page.goto('/profile')
  await expect(page.getByLabel('Full name')).toHaveValue('Amara Nwosu')
  await expect(page.getByText('1 CV uploaded')).toBeVisible()
})

test('notifications list the interview invitation', async ({ page }) => {
  await page.goto('/notifications')
  await expect(page.getByText('Mountainview Labs proposed an interview for Backend Engineering Intern.')).toBeVisible()
})

test('an applicant cannot open the company app', async ({ page }) => {
  await page.goto('/company')
  await expect(page).not.toHaveURL(/\/company$/)
})
