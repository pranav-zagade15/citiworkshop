import assert from 'node:assert/strict'
import { after, before, test } from 'node:test'
import { readFile } from 'node:fs/promises'
import { createServer } from 'vite'
import React from 'react'
import { renderToString } from 'react-dom/server'

let vite
const originalWarn = console.warn

const session = {
  access_token: 'test-token',
  user: {
    name: 'Swasti Arya',
    email: 'swasti.arya@acme.test',
    title: 'HR Business Partner',
    role: 'hr_admin',
    employee_id: 2,
  },
}

before(async () => {
  console.warn = (...args) => {
    if (String(args[0]).startsWith('MUI Grid:')) return
    originalWarn(...args)
  }
  globalThis.window = {
    setTimeout,
    clearTimeout,
    localStorage: {
      getItem: () => null,
      setItem: () => undefined,
      removeItem: () => undefined,
    },
  }
  vite = await createServer({
    root: new URL('..', import.meta.url).pathname,
    appType: 'custom',
    logLevel: 'silent',
    server: { middlewareMode: true, hmr: false },
  })
})

after(async () => {
  await vite.close()
  console.warn = originalWarn
  delete globalThis.window
  delete globalThis.fetch
})

async function load(path) {
  return vite.ssrLoadModule(path)
}

function render(element) {
  return renderToString(element)
}

test('login page renders sign-in form, Citi branding, and all quick login roles', async () => {
  const LoginPage = (await load('/src/pages/LoginPage.jsx')).default
  const html = render(React.createElement(LoginPage, { onAuthenticated: () => undefined }))

  assert.match(html, /Welcome to Performance Center/)
  assert.match(html, /Quick Demo Login/)
  assert.match(html, /HR Admin/)
  assert.match(html, /Manager/)
  assert.match(html, /Employee/)
  assert.match(html, /citi-logo\.png/)
  assert.match(html, /type="email"/)
  assert.match(html, /type="password"/)
})

test('quick login configuration uses the expected demo credentials', async () => {
  const source = await readFile(new URL('../src/pages/LoginPage.jsx', import.meta.url), 'utf8')

  assert.match(source, /swasti\.arya@acme\.test/)
  assert.match(source, /admin123/)
  assert.match(source, /asha\.raman@acme\.test/)
  assert.match(source, /manager123/)
  assert.match(source, /rahul\.sharma@acme\.test/)
  assert.match(source, /employee123/)
  assert.match(source, /quickLogin\(role\.email, role\.password\)/)
})

test('API login sends JSON payload to the proxied backend service URL', async () => {
  const calls = []
  globalThis.fetch = async (url, options) => {
    calls.push({ url, options })
    return new Response(JSON.stringify({ access_token: 'token', user: session.user }), {
      status: 200,
      headers: { 'Content-Type': 'application/json' },
    })
  }

  const { login } = await load('/src/services/api.js')
  const response = await login('swasti.arya@acme.test', 'admin123')

  assert.equal(response.access_token, 'token')
  assert.equal(calls.length, 1)
  assert.equal(calls[0].url, 'http://localhost:3001/api/performance-service/auth/login')
  assert.equal(calls[0].options.method, 'POST')
  assert.deepEqual(JSON.parse(calls[0].options.body), {
    email: 'swasti.arya@acme.test',
    password: 'admin123',
  })
  assert.equal(calls[0].options.headers['Content-Type'], 'application/json')
})

test('API service includes bearer token for protected table requests', async () => {
  const calls = []
  globalThis.fetch = async (url, options) => {
    calls.push({ url, options })
    return new Response(JSON.stringify({ items: [], total: 0, page: 1, page_size: 10 }), {
      status: 200,
      headers: { 'Content-Type': 'application/json' },
    })
  }

  const { getEmployees } = await load('/src/services/api.js')
  await getEmployees('protected-token', { page: 1, page_size: 10, status: 'active' })

  assert.equal(calls[0].url, 'http://localhost:3001/api/performance-service/employees?page=1&page_size=10&status=active')
  assert.equal(calls[0].options.headers.Authorization, 'Bearer protected-token')
})

test('dashboard renders loading state and core analytics sections', async () => {
  const DashboardPage = (await load('/src/pages/DashboardPage.jsx')).default
  const html = render(React.createElement(DashboardPage, { session, onNavigate: () => undefined }))

  assert.match(html, /Welcome,[\s\S]*Swasti Arya/)
  assert.match(html, /Organization-wide performance/)
  assert.match(html, /MuiSkeleton/)
  assert.match(html, /Core modules/)
})

test('role-based UI renders management actions for admins and hides them for employees', async () => {
  const EmployeesPage = (await load('/src/pages/EmployeesPage.jsx')).default
  const adminHtml = render(React.createElement(EmployeesPage, { session, onBack: () => undefined, onNotify: () => undefined }))
  const employeeHtml = render(
    React.createElement(EmployeesPage, {
      session: { ...session, user: { ...session.user, role: 'employee' } },
      onBack: () => undefined,
      onNotify: () => undefined,
    }),
  )

  assert.match(adminHtml, /Add employee/)
  assert.doesNotMatch(employeeHtml, /Add employee/)
})

test('employee table and form validation markup render expected fields', async () => {
  const EmployeesPage = (await load('/src/pages/EmployeesPage.jsx')).default
  const html = render(React.createElement(EmployeesPage, { session, onBack: () => undefined, onNotify: () => undefined }))

  assert.match(html, /Employee/)
  assert.match(html, /Title/)
  assert.match(html, /Status/)
  assert.match(html, /Search employees/)
})
