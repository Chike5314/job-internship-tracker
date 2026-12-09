import { test, expect } from './fixtures.ts'

// Signed in as a platform admin, with one company waiting for verification.
test.use({ role: 'admin' })

test('the overview shows the company waiting for verification @smoke', async ({ page, pageErrors }) => {
  await page.goto('/admin')
  await expect(page.getByText('One company is waiting for verification.')).toBeVisible()
  await expect(page.getByText('Sunrise Logistics')).toBeVisible()
  expect(pageErrors).toEqual([])
})

test('companies lists every company by standing', async ({ page }) => {
  await page.goto('/admin/companies')
  await expect(page.getByText('Sunrise Logistics')).toBeVisible()
  await expect(page.getByRole('button', { name: 'Add a company' }).or(page.getByRole('link', { name: 'Add a company' }))).toBeVisible()
})
