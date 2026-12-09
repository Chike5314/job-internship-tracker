import { test as base, expect, type Page, type Route } from '@playwright/test'
import { signInAs, type Role } from './auth.ts'
import * as data from './data.ts'

export const API = 'https://api.e2e.test'
export const jobs = data.jobs

type Json = Record<string, unknown>
type Handler = (match: RegExpMatchArray, url: URL) => Json | undefined

const notFound = (message: string) => ({ status: 404, json: { error: { code: 'NOT_FOUND', message } } })

const recruiterApplication = (id: string): Json | undefined => {
  const detail = data.applicationDetails[id] as Json | undefined
  if (!detail) return undefined
  return {
    application: {
      ...detail,
      applicant: {
        userId: data.applicant.userId,
        fullName: data.applicant.fullName,
        email: data.applicant.email,
        skills: data.applicant.skills,
        academicInfo: data.applicant.academicInfo,
      },
    },
  }
}

/**
 * Every GET the app makes, answered from data.ts. Ordered the way API Gateway
 * ranks them: a literal segment such as /jobs/mine comes before /jobs/{id}.
 * Returning undefined means "no such record" and answers 404.
 */
function routes(role: Role | undefined): [RegExp, Handler][] {
  const find = (id: string) => [...data.jobs, data.draftJob].find((j) => j.jobId === id)
  return [
    [/^\/jobs$/, (_m, url) => {
      const q = (url.searchParams.get('q') ?? '').toLowerCase()
      const found = data.jobs.filter((j) => !q || String(j.title).toLowerCase().includes(q) || String(j.companyName).toLowerCase().includes(q))
      return { count: found.length, jobs: found }
    }],
    [/^\/jobs\/mine$/, () => {
      const mine = [...data.jobs, data.draftJob]
      return { count: mine.length, jobs: mine }
    }],
    [/^\/jobs\/mine\/([^/]+)$/, (m) => (find(m[1]) ? { job: find(m[1]) } : undefined)],
    [/^\/jobs\/([^/]+)\/applications$/, (m) => {
      const job = find(m[1])
      if (!job) return undefined
      const rows = m[1] === 'job_backend' ? data.pipeline : []
      return { job: { jobId: job.jobId, title: job.title }, count: rows.length, applications: rows }
    }],
    [/^\/jobs\/([^/]+)\/analytics$/, (m) => (m[1] === 'job_backend' ? data.jobAnalytics : undefined)],
    [/^\/jobs\/([^/]+)\/applied$/, (m) => (find(m[1]) ? { job: find(m[1]), company: data.company } : undefined)],
    [/^\/jobs\/([^/]+)$/, (m) => {
      const job = data.jobs.find((j) => j.jobId === m[1])
      return job ? { job, company: data.company } : undefined
    }],
    [/^\/profile$/, () => ({ profile: data.applicant })],
    [/^\/profile\/cvs$/, () => ({ cvs: data.cvs, totalUploaded: data.cvs.length })],
    [/^\/applications\/me$/, () => ({ count: data.myApplications.length, applications: data.myApplications })],
    [/^\/applications\/([^/]+)$/, (m) => {
      if (role === 'company') return recruiterApplication(m[1])
      const application = data.applicationDetails[m[1]]
      return application ? { application } : undefined
    }],
    [/^\/notifications$/, () => {
      const list = role === 'applicant' ? data.notifications : []
      return { unreadCount: list.filter((n) => !n.read).length, count: list.length, notifications: list }
    }],
    [/^\/companies\/mine$/, () => ({ company: data.company })],
    [/^\/companies$/, (_m, url) => {
      const status = url.searchParams.get('status') ?? 'PENDING_VERIFICATION'
      const companies = [data.company, data.pendingCompany].filter((c) => c.verificationStatus === status)
      return { status, count: companies.length, companies }
    }],
    [/^\/companies\/([^/]+)\/analytics$/, () => data.companyAnalytics],
    [/^\/companies\/([^/]+)\/interviews$/, () => ({
      from: null,
      to: null,
      count: data.companyInterviews.length,
      interviews: data.companyInterviews,
      awaitingOutcome: [],
    })],
    [/^\/companies\/([^/]+)\/applicants$/, () => ({ companyId: data.company.companyId, applicants: data.companyApplicants })],
    [/^\/companies\/([^/]+)$/, (m) => {
      const company = [data.company, data.pendingCompany].find((c) => c.companyId === m[1])
      return company ? { company } : undefined
    }],
    [/^\/admin\/overview$/, () => data.adminOverview],
  ]
}

/**
 * Answers every call to the API host. A GET this file does not know, and every
 * write, answers 404 with a message naming the path, so a page that starts
 * calling a new route shows an error state and its test fails rather than
 * quietly reaching a real backend.
 */
export async function mockApi(page: Page, role?: Role) {
  const table = routes(role)
  await page.route(`${API}/**`, async (route: Route) => {
    const url = new URL(route.request().url())
    const path = url.pathname
    if (route.request().method() === 'GET') {
      for (const [pattern, handler] of table) {
        const match = path.match(pattern)
        if (!match) continue
        const json = handler(match, url)
        if (json) return route.fulfill({ json })
        if (/^\/jobs\/[^/]+$/.test(path)) return route.fulfill(notFound('We could not find that posting.'))
        return route.fulfill(notFound(`Nothing at ${path}`))
      }
    }
    // The one write a journey test completes: sending an application. Any other
    // write answers 404, so a test that starts relying on one has to add it here.
    if (route.request().method() === 'POST' && path === '/applications') {
      const body = route.request().postDataJSON() as { jobId: string }
      const job = data.jobs.find((j) => j.jobId === body.jobId)
      const application = {
        applicationId: 'appl_new',
        jobId: body.jobId,
        jobTitle: job?.title,
        companyName: data.company.companyName,
        status: 'SUBMITTED',
        appliedAt: new Date().toISOString(),
        canEdit: true,
        isFinal: false,
      }
      return route.fulfill({ status: 201, json: { application, message: 'Application submitted.' } })
    }
    return route.fulfill(notFound(`No fixture for ${route.request().method()} ${path}`))
  })
  // The fake session never needs Cognito: its tokens are valid for a day.
  await page.route('https://cognito-idp.**', (route) => route.abort())
}

export const test = base.extend<{ role: Role | undefined; api: void; pageErrors: string[] }>({
  // Set with test.use({ role: 'company' }) to start the page signed in.
  role: [undefined, { option: true }],
  // Automatic, so no test can reach a real backend by forgetting to ask for it.
  api: [
    async ({ page, role }, provide) => {
      if (role) await signInAs(page, role)
      await mockApi(page, role)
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
