const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:3001'
const SERVICE_NAME = 'performance-service'

function trimTrailingSlash(value) {
  return String(value || '').replace(/\/+$/, '')
}

function getServiceBaseUrl() {
  const endpoints = import.meta.env.VITE_API_ENDPOINTS
  const proxyBaseUrl = `${trimTrailingSlash(API_BASE_URL)}/api/${SERVICE_NAME}`

  if (endpoints) {
    try {
      const parsed = JSON.parse(endpoints)
      if (parsed[SERVICE_NAME]) {
        return proxyBaseUrl
      }
    } catch {
      return proxyBaseUrl
    }
  }

  return proxyBaseUrl
}

function getErrorMessage(error) {
  if (error?.name === 'AbortError') {
    return 'Request timed out. Please confirm the backend server is running and try again.'
  }

  if (error instanceof TypeError) {
    return 'Unable to reach the backend. Please confirm the API proxy is running on http://localhost:3001.'
  }

  return error?.message || 'Request failed'
}

function delay(milliseconds) {
  return new Promise((resolve) => {
    window.setTimeout(resolve, milliseconds)
  })
}

async function fetchWithTimeout(url, options, timeoutMs) {
  const controller = new AbortController()
  const timeoutId = window.setTimeout(() => controller.abort(), timeoutMs)

  try {
    return await fetch(url, {
      ...options,
      signal: controller.signal,
    })
  } finally {
    window.clearTimeout(timeoutId)
  }
}

async function request(path, options = {}) {
  const {
    token,
    headers,
    retry,
    timeoutMs = 15000,
    ...fetchOptions
  } = options
  const method = fetchOptions.method || 'GET'
  const retryCount = retry ?? (method === 'GET' || path === '/auth/login' ? 1 : 0)
  const url = `${getServiceBaseUrl()}${path}`
  const requestOptions = {
    ...fetchOptions,
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(headers || {}),
    },
  }

  let lastError

  for (let attempt = 0; attempt <= retryCount; attempt += 1) {
    try {
      const response = await fetchWithTimeout(url, requestOptions, timeoutMs)
      const data = response.status === 204 ? {} : await response.json().catch(() => ({}))

      if (!response.ok) {
        throw new Error(data.detail || data.message || `Request failed with status ${response.status}`)
      }

      return data
    } catch (error) {
      lastError = error
      if (attempt < retryCount) {
        await delay(350)
      }
    }
  }

  throw new Error(getErrorMessage(lastError))
}

export function login(email, password) {
  return request('/auth/login', {
    method: 'POST',
    body: JSON.stringify({ email, password }),
  })
}

export function getHealth() {
  return request('/health')
}

export function getCatalogSummary(token) {
  return request('/catalog/summary', { token })
}

export function getAnalyticsSummary(token, params = {}) {
  return request(`/analytics/summary${toQueryString(params)}`, { token })
}

export function getHighPerformers(token, params = {}) {
  return request(`/analytics/high-performers${toQueryString(params)}`, { token })
}

export function getSkillGaps(token, params = {}) {
  return request(`/analytics/skill-gaps${toQueryString(params)}`, { token })
}

export function getPromotionReadiness(token, params = {}) {
  return request(`/analytics/promotion-readiness${toQueryString(params)}`, { token })
}

export function getAttritionRisk(token, params = {}) {
  return request(`/analytics/attrition-risk${toQueryString(params)}`, { token })
}

export function getProjectOutcomes(token, params = {}) {
  return request(`/analytics/project-outcomes${toQueryString(params)}`, { token })
}

export function getTeamProductivity(token, params = {}) {
  return request(`/analytics/team-productivity${toQueryString(params)}`, { token })
}

export function getTrainingCompletion(token, params = {}) {
  return request(`/analytics/training-completion${toQueryString(params)}`, { token })
}

export function getRatingDistribution(token, params = {}) {
  return request(`/analytics/rating-distribution${toQueryString(params)}`, { token })
}

export function getSkillDistribution(token, params = {}) {
  return request(`/analytics/skill-distribution${toQueryString(params)}`, { token })
}

export function getDevelopmentCompletion(token, params = {}) {
  return request(`/analytics/development-completion${toQueryString(params)}`, { token })
}

export function getGrowthSummary(token, params = {}) {
  return request(`/analytics/growth-summary${toQueryString(params)}`, { token })
}

function toQueryString(params) {
  const query = new URLSearchParams()

  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== '') {
      query.set(key, value)
    }
  })

  const serialized = query.toString()
  return serialized ? `?${serialized}` : ''
}

export function getEmployees(token, params = {}) {
  return request(`/employees${toQueryString(params)}`, { token })
}

export function getEmployee(token, employeeId) {
  return request(`/employees/${employeeId}`, { token })
}

export function createEmployee(token, employee) {
  return request('/employees', {
    method: 'POST',
    token,
    body: JSON.stringify(employee),
  })
}

export function updateEmployee(token, employeeId, employee) {
  return request(`/employees/${employeeId}`, {
    method: 'PUT',
    token,
    body: JSON.stringify(employee),
  })
}

export function deleteEmployee(token, employeeId) {
  return request(`/employees/${employeeId}`, {
    method: 'DELETE',
    token,
  })
}

export function getPerformanceReviews(token, params = {}) {
  return request(`/performance-reviews${toQueryString(params)}`, { token })
}

export function getPerformanceReview(token, reviewId) {
  return request(`/performance-reviews/${reviewId}`, { token })
}

export function createPerformanceReview(token, review) {
  return request('/performance-reviews', {
    method: 'POST',
    token,
    body: JSON.stringify(review),
  })
}

export function updatePerformanceReview(token, reviewId, review) {
  return request(`/performance-reviews/${reviewId}`, {
    method: 'PUT',
    token,
    body: JSON.stringify(review),
  })
}

export function deletePerformanceReview(token, reviewId) {
  return request(`/performance-reviews/${reviewId}`, {
    method: 'DELETE',
    token,
  })
}

export function getCompetencies(token, params = {}) {
  return request(`/competencies${toQueryString(params)}`, { token })
}

export function createCompetency(token, competency) {
  return request('/competencies', {
    method: 'POST',
    token,
    body: JSON.stringify(competency),
  })
}

export function updateCompetency(token, competencyId, competency) {
  return request(`/competencies/${competencyId}`, {
    method: 'PUT',
    token,
    body: JSON.stringify(competency),
  })
}

export function deleteCompetency(token, competencyId) {
  return request(`/competencies/${competencyId}`, {
    method: 'DELETE',
    token,
  })
}

export function getEmployeeSkills(token, params = {}) {
  return request(`/employee-skills${toQueryString(params)}`, { token })
}

export function createEmployeeSkill(token, skill) {
  return request('/employee-skills', {
    method: 'POST',
    token,
    body: JSON.stringify(skill),
  })
}

export function updateEmployeeSkill(token, skillId, skill) {
  return request(`/employee-skills/${skillId}`, {
    method: 'PUT',
    token,
    body: JSON.stringify(skill),
  })
}

export function deleteEmployeeSkill(token, skillId) {
  return request(`/employee-skills/${skillId}`, {
    method: 'DELETE',
    token,
  })
}

export function getDevelopmentPlans(token, params = {}) {
  return request(`/development-plans${toQueryString(params)}`, { token })
}

export function createDevelopmentPlan(token, plan) {
  return request('/development-plans', {
    method: 'POST',
    token,
    body: JSON.stringify(plan),
  })
}

export function updateDevelopmentPlan(token, planId, plan) {
  return request(`/development-plans/${planId}`, {
    method: 'PUT',
    token,
    body: JSON.stringify(plan),
  })
}

export function deleteDevelopmentPlan(token, planId) {
  return request(`/development-plans/${planId}`, {
    method: 'DELETE',
    token,
  })
}

export function getTrainingRecords(token, params = {}) {
  return request(`/training-records${toQueryString(params)}`, { token })
}

export function createTrainingRecord(token, record) {
  return request('/training-records', {
    method: 'POST',
    token,
    body: JSON.stringify(record),
  })
}

export function updateTrainingRecord(token, recordId, record) {
  return request(`/training-records/${recordId}`, {
    method: 'PUT',
    token,
    body: JSON.stringify(record),
  })
}

export function deleteTrainingRecord(token, recordId) {
  return request(`/training-records/${recordId}`, {
    method: 'DELETE',
    token,
  })
}

export function getProjects(token, params = {}) {
  return request(`/projects${toQueryString(params)}`, { token })
}

export function getProjectAssignments(token, params = {}) {
  return request(`/projects/assignments${toQueryString(params)}`, { token })
}
