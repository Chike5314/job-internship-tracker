import { test as base, expect, type Page } from '@playwright/test'

export const API = 'https://api.e2e.test'

const company = {
  companyId: 'co_mountainview',
  companyName: 'Mountainview Labs',
  verificationStatus: 'VERIFIED',
  companyWebsiteUrl: 'https://mountainview.example.com',
}

export const jobs = [
  {
    jobId: 'job_backend',
    companyId: company.companyId,
    companyName: company.companyName,
    title: 'Backend Engineering Intern',
    description: 'Build serverless APIs with Python and AWS.',
    opportunityType: 'PROFESSIONAL_INTERNSHIP',
    workModality: 'REMOTE',
    postingStatus: 'PUBLISHED',
    documentRequirements: [{ key: 'CV', label: 'CV', kind: 'FILE', required: true }],
    createdAt: '2026-12-01T09:00:00Z',
    isOpen: true,
    applicationDeadline: '2027-01-31T23:59:59Z',
    city: 'Buea',
    country: 'Cameroon',
    skills: ['Python', 'AWS'],
  },
  {
    jobId: 'job_designer',
    companyId: company.companyId,
    companyName: company.companyName,
    title: 'Product Designer',
    description: 'Design the tools recruiters use every day.',
    opportunityType: 'FULL_TIME_JOB',
    workModality: 'HYBRID',
    postingStatus: 'PUBLISHED',
    documentRequirements: [{ key: 'CV', label: 'CV', kind: 'FILE', required: true }],
    createdAt: '2026-12-02T09:00:00Z',
    isOpen: true,
    city: 'Douala',
    country: 'Cameroon',
  },
]

/**
 * Answers every call to the API host from the data above. A route this file does
 * not know answers 404 with a message naming the path, so a page that starts
 * calling a new route shows an error state and its test fails.
 */
export async function mockApi(page: Page) {
  await page.route(`${API}/**`, async (route) => {
    const url = new URL(route.request().url())
    const path = url.pathname
    if (route.request().method() === 'GET' && path === '/jobs') {
      const q = (url.searchParams.get('q') ?? '').toLowerCase()
      const found = jobs.filter((j) => !q || j.title.toLowerCase().includes(q) || j.companyName.toLowerCase().includes(q))
      return route.fulfill({ json: { count: found.length, jobs: found } })
    }
    const detail = path.match(/^\/jobs\/([^/]+)$/)
    if (route.request().method() === 'GET' && detail) {
      const job = jobs.find((j) => j.jobId === detail[1])
      return job
        ? route.fulfill({ json: { job, company } })
        : route.fulfill({ status: 404, json: { error: { code: 'NOT_FOUND', message: 'We could not find that posting.' } } })
    }
    return route.fulfill({ status: 404, json: { error: { code: 'NOT_FOUND', message: `No fixture for ${path}` } } })
  })
  // Nothing in a signed out session should reach Cognito.
  await page.route('https://cognito-idp.**', (route) => route.abort())
}

export const test = base.extend<{ api: void; pageErrors: string[] }>({
  // Automatic, so no test can reach a real backend by forgetting to ask for it.
  api: [
    async ({ page }, provide) => {
      await mockApi(page)
      await provide()
    },
    { auto: true },
  ],
  pageErrors: async ({ page }, provide) => {
    const errors: string[] = []
    page.on('pageerror', (error) => errors.push(error.message))
    await provide(errors)
  },
})

export { expect }
