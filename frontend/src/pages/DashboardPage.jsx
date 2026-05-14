import { useEffect, useState } from 'react'
import {
  Alert,
  Box,
  Chip,
  Divider,
  Grid,
  LinearProgress,
  Paper,
  Skeleton,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  TextField,
  Typography,
} from '@mui/material'
import AssignmentTurnedInIcon from '@mui/icons-material/AssignmentTurnedIn'
import BarChartIcon from '@mui/icons-material/BarChart'
import BusinessCenterIcon from '@mui/icons-material/BusinessCenter'
import SchoolIcon from '@mui/icons-material/School'
import TrendingUpIcon from '@mui/icons-material/TrendingUp'
import PsychologyIcon from '@mui/icons-material/Psychology'
import PeopleIcon from '@mui/icons-material/People'
import WarningAmberIcon from '@mui/icons-material/WarningAmber'
import WorkspacePremiumIcon from '@mui/icons-material/WorkspacePremium'
import {
  getAnalyticsSummary,
  getAttritionRisk,
  getCatalogSummary,
  getDevelopmentCompletion,
  getGrowthSummary,
  getHealth,
  getHighPerformers,
  getPromotionReadiness,
  getProjectOutcomes,
  getRatingDistribution,
  getSkillDistribution,
  getSkillGaps,
  getTeamProductivity,
  getTrainingCompletion,
} from '../services/api'
import MetricTile from '../components/MetricTile'

const moduleCards = [
  {
    title: 'Employees',
    icon: <PeopleIcon />,
    description: 'Employee directory, reporting details, status, and career level.',
    view: 'employees',
  },
  {
    title: 'Performance Reviews',
    icon: <AssignmentTurnedInIcon />,
    description: 'Review history, ratings, reviewer feedback, and review status.',
    view: 'performance-reviews',
  },
  {
    title: 'Projects',
    icon: <BusinessCenterIcon />,
    description: 'Project delivery, team assignments, outcome scores, and productivity signals.',
    view: 'projects',
  },
  {
    title: 'Development Plans',
    icon: <TrendingUpIcon />,
    description: 'Career goals, growth actions, success measures, and progress.',
    view: 'training-development',
  },
  {
    title: 'Competencies',
    icon: <PsychologyIcon />,
    description: 'Skill catalog, target levels, employee assessments, and gaps.',
    view: 'skills',
  },
  {
    title: 'Training Records',
    icon: <SchoolIcon />,
    description: 'Courses, completion status, scores, and development evidence.',
    view: 'training-development',
  },
]

const levelLabels = {
  1: 'Beginner',
  2: 'Intermediate',
  3: 'Advanced',
  4: 'Expert',
}

function formatPercent(value) {
  return `${Number(value || 0).toFixed(1)}%`
}

function InsightBar({ label, value, max, helper }) {
  const width = max ? Math.min((value / max) * 100, 100) : 0

  return (
    <Stack spacing={0.75}>
      <Stack direction="row" justifyContent="space-between" spacing={2}>
        <Typography variant="body2">{label}</Typography>
        <Typography variant="body2" color="text.secondary">
          {helper || value}
        </Typography>
      </Stack>
      <Box className="insight-bar">
        <Box className="insight-bar-fill" sx={{ width: `${width}%` }} />
      </Box>
    </Stack>
  )
}

function EmptyState({ children }) {
  return (
    <Box className="empty-state">
      <Typography color="text.secondary">{children}</Typography>
    </Box>
  )
}

function getSettledValue(results, key, fallback) {
  return results[key]?.status === 'fulfilled' ? results[key].value : fallback
}

function getFailedLabels(results) {
  return Object.entries(results)
    .filter(([, result]) => result.status === 'rejected')
    .map(([key]) => key.replace(/([A-Z])/g, ' $1').toLowerCase())
}

async function settleDashboardRequests(requestEntries, limit = 6) {
  const entries = Object.entries(requestEntries)
  const settledEntries = []

  for (let index = 0; index < entries.length; index += limit) {
    const batch = entries.slice(index, index + limit)
    const settledBatch = await Promise.all(
      batch.map(async ([key, request]) => [key, await Promise.resolve(request()).then(
        (value) => ({ status: 'fulfilled', value }),
        (reason) => ({ status: 'rejected', reason }),
      )]),
    )
    settledEntries.push(...settledBatch)
  }

  return Object.fromEntries(settledEntries)
}

function DashboardPage({ session, onNavigate }) {
  const [summary, setSummary] = useState(null)
  const [analytics, setAnalytics] = useState(null)
  const [highPerformers, setHighPerformers] = useState([])
  const [skillGaps, setSkillGaps] = useState([])
  const [promotionReadiness, setPromotionReadiness] = useState([])
  const [attritionRisk, setAttritionRisk] = useState({ items: [], summary: {} })
  const [projectOutcomes, setProjectOutcomes] = useState({ items: [], summary: {} })
  const [teamProductivity, setTeamProductivity] = useState({ items: [], summary: {} })
  const [trainingCompletion, setTrainingCompletion] = useState(null)
  const [developmentCompletion, setDevelopmentCompletion] = useState(null)
  const [ratingDistribution, setRatingDistribution] = useState([])
  const [skillDistribution, setSkillDistribution] = useState([])
  const [growthSummary, setGrowthSummary] = useState(null)
  const [health, setHealth] = useState(null)
  const [query, setQuery] = useState('')
  const [error, setError] = useState('')

  useEffect(() => {
    async function loadDashboard() {
      try {
        setError('')
        const requestEntries = {
          health: () => getHealth(),
          summary: () => getCatalogSummary(session.access_token),
          analytics: () => getAnalyticsSummary(session.access_token),
          highPerformers: () => getHighPerformers(session.access_token, { page_size: 5 }),
          skillGaps: () => getSkillGaps(session.access_token, { page_size: 5 }),
          promotionReadiness: () => getPromotionReadiness(session.access_token, { page_size: 5 }),
          attritionRisk: () => getAttritionRisk(session.access_token, { page_size: 5 }),
          projectOutcomes: () => getProjectOutcomes(session.access_token, { page_size: 5 }),
          teamProductivity: () => getTeamProductivity(session.access_token, { page_size: 5 }),
          trainingCompletion: () => getTrainingCompletion(session.access_token),
          ratingDistribution: () => getRatingDistribution(session.access_token),
          skillDistribution: () => getSkillDistribution(session.access_token),
          developmentCompletion: () => getDevelopmentCompletion(session.access_token),
          growthSummary: () => getGrowthSummary(session.access_token),
        }
        const results = await settleDashboardRequests(requestEntries)
        const healthData = getSettledValue(results, 'health', { database: 'unavailable' })
        const summaryData = getSettledValue(results, 'summary', null)
        const analyticsData = getSettledValue(results, 'analytics', {})
        const highPerformersData = getSettledValue(results, 'highPerformers', { items: [] })
        const skillGapsData = getSettledValue(results, 'skillGaps', { items: [] })
        const promotionData = getSettledValue(results, 'promotionReadiness', { items: [] })
        const attritionData = getSettledValue(results, 'attritionRisk', { items: [], summary: {} })
        const projectOutcomeData = getSettledValue(results, 'projectOutcomes', { items: [], summary: {} })
        const teamProductivityData = getSettledValue(results, 'teamProductivity', { items: [], summary: {} })
        const trainingData = getSettledValue(results, 'trainingCompletion', null)
        const ratingData = getSettledValue(results, 'ratingDistribution', { items: [] })
        const skillData = getSettledValue(results, 'skillDistribution', { items: [] })
        const developmentData = getSettledValue(results, 'developmentCompletion', null)
        const growthData = getSettledValue(results, 'growthSummary', null)
        const failedLabels = getFailedLabels(results)

        setHealth(healthData)
        setSummary(summaryData)
        setAnalytics(analyticsData)
        setHighPerformers(highPerformersData.items || [])
        setSkillGaps(skillGapsData.items || [])
        setPromotionReadiness(promotionData.items || [])
        setAttritionRisk(attritionData || { items: [], summary: {} })
        setProjectOutcomes(projectOutcomeData || { items: [], summary: {} })
        setTeamProductivity(teamProductivityData || { items: [], summary: {} })
        setTrainingCompletion(trainingData)
        setRatingDistribution(ratingData.items || [])
        setSkillDistribution(skillData.items || [])
        setDevelopmentCompletion(developmentData)
        setGrowthSummary(growthData)

        if (failedLabels.length) {
          setError(`Some dashboard data could not load: ${failedLabels.join(', ')}. Available sections are still shown.`)
        }
      } catch (err) {
        setError(err.message)
        setAnalytics({})
        setHealth({ database: 'unavailable' })
      }
    }

    loadDashboard()
  }, [session.access_token])

  const counts = summary?.counts || {}
  const maxRatingCount = Math.max(...ratingDistribution.map((item) => item.count), 0)
  const maxSkillCount = Math.max(...skillDistribution.map((item) => item.employee_count), 0)
  const maxRiskCount = Math.max(...Object.values(attritionRisk.summary || {}), 0)
  const filteredModules = moduleCards.filter((item) =>
    item.title.toLowerCase().includes(query.toLowerCase()),
  )

  return (
    <Stack spacing={3}>
      <Paper className="hero-panel" variant="outlined">
        <Stack spacing={2}>
          <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1} justifyContent="space-between">
            <Box>
              <Typography variant="h4" component="h2">
                Welcome, {session.user.name}
              </Typography>
              <Typography color="text.secondary">
                Organization-wide performance, skills, training, and development insights.
              </Typography>
            </Box>
            <Chip
              color={health?.database === 'ok' ? 'success' : 'warning'}
              label={`Database ${health?.database || 'checking'}`}
            />
          </Stack>

          {!analytics && !error && <LinearProgress />}
          {error && <Alert severity="error">{error}</Alert>}
        </Stack>
      </Paper>

      <Grid container spacing={2}>
        <Grid item xs={12} sm={6} md={2.4}>
          {analytics ? (
            <MetricTile label="Employees" value={analytics.employees ?? counts.employees ?? '-'} helper="People in scope" icon={<PeopleIcon fontSize="small" />} trend="Live roster" />
          ) : (
            <Skeleton variant="rounded" height={142} />
          )}
        </Grid>
        <Grid item xs={12} sm={6} md={2.4}>
          {analytics ? (
            <MetricTile label="Avg rating" value={analytics.average_rating ?? '-'} helper="Review performance" icon={<BarChartIcon fontSize="small" />} trend="1-5 scale" />
          ) : (
            <Skeleton variant="rounded" height={142} />
          )}
        </Grid>
        <Grid item xs={12} sm={6} md={2.4}>
          {analytics ? (
            <MetricTile label="High performers" value={analytics.high_performers ?? '-'} helper="Rating 4.0+" icon={<WorkspacePremiumIcon fontSize="small" />} trend="Promotion signal" />
          ) : (
            <Skeleton variant="rounded" height={142} />
          )}
        </Grid>
        <Grid item xs={12} sm={6} md={2.4}>
          {analytics ? (
            <MetricTile label="Skill gaps" value={analytics.skill_gaps ?? '-'} helper="Below target" icon={<WarningAmberIcon fontSize="small" />} trend="Needs attention" />
          ) : (
            <Skeleton variant="rounded" height={142} />
          )}
        </Grid>
        <Grid item xs={12} sm={6} md={2.4}>
          {analytics ? (
            <MetricTile label="Training done" value={formatPercent(analytics.training_completion_percent)} helper="Completion rate" icon={<SchoolIcon fontSize="small" />} trend="Learning health" />
          ) : (
            <Skeleton variant="rounded" height={142} />
          )}
        </Grid>
      </Grid>

      <Grid container spacing={2}>
        <Grid item xs={12} lg={7}>
          <Paper className="table-panel" variant="outlined">
            <Stack spacing={2}>
              <Box>
                <Typography variant="h5" component="h3">
                  High performers
                </Typography>
                <Typography color="text.secondary">
                  Employees ranked by average review rating with completed growth activity.
                </Typography>
              </Box>
              <TableContainer>
                <Table size="small">
                  <TableHead>
                    <TableRow>
                      <TableCell>Employee</TableCell>
                      <TableCell>Role</TableCell>
                      <TableCell>Rating</TableCell>
                      <TableCell>Training</TableCell>
                      <TableCell>Plans</TableCell>
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {highPerformers.map((employee) => (
                      <TableRow key={employee.employee_id} hover>
                        <TableCell>{employee.name}</TableCell>
                        <TableCell>{employee.title}</TableCell>
                        <TableCell>{employee.average_rating}</TableCell>
                        <TableCell>{employee.completed_training}</TableCell>
                        <TableCell>{employee.completed_plans}</TableCell>
                      </TableRow>
                    ))}
                    {!highPerformers.length && (
                      <TableRow>
                        <TableCell colSpan={5}>
                          <EmptyState>No high performer data yet.</EmptyState>
                        </TableCell>
                      </TableRow>
                    )}
                  </TableBody>
                </Table>
              </TableContainer>
            </Stack>
          </Paper>
        </Grid>

        <Grid item xs={12} lg={5}>
          <Paper className="table-panel" variant="outlined">
            <Stack spacing={2}>
              <Box>
                <Typography variant="h5" component="h3">
                  Promotion readiness
                </Typography>
                <Typography color="text.secondary">
                  Composite score from ratings, competencies, training, and plan progress.
                </Typography>
              </Box>
              <Stack spacing={1.5}>
                {promotionReadiness.map((employee) => (
                  <Box key={employee.employee_id}>
                    <Stack direction="row" justifyContent="space-between" spacing={2}>
                      <Box>
                        <Typography variant="subtitle2">{employee.name}</Typography>
                        <Typography variant="caption" color="text.secondary">
                          {employee.title}
                        </Typography>
                      </Box>
                      <Chip label={`${employee.readiness_score}/100`} size="small" color={employee.readiness_score >= 70 ? 'success' : 'default'} />
                    </Stack>
                    <LinearProgress variant="determinate" value={Math.min(employee.readiness_score, 100)} className="readiness-progress" />
                  </Box>
                ))}
                {!promotionReadiness.length && (
                  <EmptyState>No promotion readiness data yet.</EmptyState>
                )}
              </Stack>
            </Stack>
          </Paper>
        </Grid>
      </Grid>

      <Grid container spacing={2}>
        <Grid item xs={12} md={6}>
          <Paper className="table-panel" variant="outlined">
            <Stack spacing={2}>
              <Box>
                <Typography variant="h5" component="h3">
                  Project outcome correlation
                </Typography>
                <Typography color="text.secondary">
                  Team review ratings compared with project performance and completion.
                </Typography>
              </Box>
              <Grid container spacing={2}>
                <Grid item xs={6}>
                  <MetricTile label="Avg team rating" value={projectOutcomes.summary?.average_team_rating ?? '-'} helper="Assigned employees" />
                </Grid>
                <Grid item xs={6}>
                  <MetricTile label="Avg project score" value={projectOutcomes.summary?.average_project_score ?? '-'} helper={projectOutcomes.summary?.correlation_signal || 'signal'} />
                </Grid>
              </Grid>
              <Stack spacing={1.25}>
                {(projectOutcomes.items || []).slice(0, 4).map((project) => (
                  <Stack key={project.project_id} direction="row" justifyContent="space-between" spacing={2}>
                    <Box>
                      <Typography variant="subtitle2">{project.project_name}</Typography>
                      <Typography variant="caption" color="text.secondary">
                        {project.department} · rating {project.team_average_rating}
                      </Typography>
                    </Box>
                    <Chip label={`${project.project_performance_score} · ${project.completion_percentage}%`} size="small" color={project.project_performance_score >= 85 ? 'success' : 'default'} />
                  </Stack>
                ))}
                {!projectOutcomes.items?.length && (
                  <EmptyState>No project outcome data available.</EmptyState>
                )}
              </Stack>
            </Stack>
          </Paper>
        </Grid>

        <Grid item xs={12} md={6}>
          <Paper className="table-panel" variant="outlined">
            <Stack spacing={2}>
              <Box>
                <Typography variant="h5" component="h3">
                  Team productivity
                </Typography>
                <Typography color="text.secondary">
                  Top teams by delivery, project success, and team performance.
                </Typography>
              </Box>
              <Stack spacing={1.25}>
                {(teamProductivity.items || []).slice(0, 5).map((project) => (
                  <Box key={project.project_id}>
                    <Stack direction="row" justifyContent="space-between" spacing={2}>
                      <Box>
                        <Typography variant="subtitle2">{project.project_name}</Typography>
                        <Typography variant="caption" color="text.secondary">
                          {project.delivery_status.replace('_', ' ')} · {project.team_size} members
                        </Typography>
                      </Box>
                      <Chip label={`${project.productivity_score}/100`} size="small" color={project.productivity_score >= 85 ? 'success' : 'default'} />
                    </Stack>
                    <LinearProgress variant="determinate" value={Math.min(project.productivity_score, 100)} className="readiness-progress" />
                  </Box>
                ))}
                {!teamProductivity.items?.length && (
                  <EmptyState>No team productivity data available.</EmptyState>
                )}
              </Stack>
            </Stack>
          </Paper>
        </Grid>
      </Grid>

      <Grid container spacing={2}>
        <Grid item xs={12} md={6}>
          <Paper className="table-panel" variant="outlined">
            <Stack spacing={2}>
              <Box>
                <Typography variant="h5" component="h3">
                  Critical skill gaps
                </Typography>
                <Typography color="text.secondary">
                  Missing competencies and levels below target.
                </Typography>
              </Box>
              <Stack spacing={1.25}>
                {skillGaps.map((employee) => (
                  <Stack key={employee.employee_id} direction="row" justifyContent="space-between" spacing={2}>
                    <Box>
                      <Typography variant="subtitle2">{employee.name}</Typography>
                      <Typography variant="caption" color="text.secondary">
                        {employee.gap_count} below target, {employee.missing_competencies} missing
                      </Typography>
                    </Box>
                    <Chip label={`${employee.critical_gaps} critical`} color={employee.critical_gaps ? 'warning' : 'default'} size="small" />
                  </Stack>
                ))}
                {!skillGaps.length && (
                  <EmptyState>No skill gaps detected.</EmptyState>
                )}
              </Stack>
            </Stack>
          </Paper>
        </Grid>

        <Grid item xs={12} md={6}>
          <Paper className="table-panel" variant="outlined">
            <Stack spacing={2}>
              <Box>
                <Typography variant="h5" component="h3">
                  Attrition risk
                </Typography>
                <Typography color="text.secondary">
                  Retention signals from ratings, learning, development, and skills.
                </Typography>
              </Box>
              <Stack spacing={1.5}>
                {['High Risk', 'Medium Risk', 'Low Risk'].map((level) => (
                  <InsightBar
                    key={level}
                    label={level}
                    value={attritionRisk.summary?.[level] || 0}
                    max={maxRiskCount}
                  />
                ))}
              </Stack>
              <Divider />
              <Stack spacing={1.25}>
                {(attritionRisk.items || []).map((employee) => (
                  <Stack key={employee.employee_id} direction="row" justifyContent="space-between" spacing={2}>
                    <Box>
                      <Typography variant="subtitle2">{employee.name}</Typography>
                      <Typography variant="caption" color="text.secondary">
                        {employee.factors?.slice(0, 2).join(', ')}
                      </Typography>
                    </Box>
                    <Chip
                      label={`${employee.risk_level} · ${employee.risk_score}`}
                      color={employee.risk_level === 'High Risk' ? 'error' : employee.risk_level === 'Medium Risk' ? 'warning' : 'success'}
                      size="small"
                    />
                  </Stack>
                ))}
                {!attritionRisk.items?.length && (
                  <EmptyState>No attrition risk signals available.</EmptyState>
                )}
              </Stack>
            </Stack>
          </Paper>
        </Grid>
      </Grid>

      <Grid container spacing={2}>
        <Grid item xs={12} md={6}>
          <Paper className="table-panel" variant="outlined">
            <Stack spacing={2}>
              <Box>
                <Typography variant="h5" component="h3">
                  Growth progress
                </Typography>
                <Typography color="text.secondary">
                  Performance, skills, development progress, and completed learning.
                </Typography>
              </Box>
              <Grid container spacing={2}>
                <Grid item xs={6}>
                  <MetricTile label="Avg skill level" value={growthSummary?.average_skill_level ?? '-'} helper="Across assessments" />
                </Grid>
                <Grid item xs={6}>
                  <MetricTile label="Plan progress" value={growthSummary ? formatPercent(growthSummary.average_development_progress) : '-'} helper="Average progress" />
                </Grid>
              </Grid>
              <Divider />
              <Stack spacing={1.5}>
                <InsightBar label="Training completion" value={trainingCompletion?.completion_percent || 0} max={100} helper={trainingCompletion ? formatPercent(trainingCompletion.completion_percent) : '-'} />
                <InsightBar label="Development completion" value={developmentCompletion?.completion_percent || 0} max={100} helper={developmentCompletion ? formatPercent(developmentCompletion.completion_percent) : '-'} />
                <InsightBar label="Average development progress" value={developmentCompletion?.average_progress || 0} max={100} helper={developmentCompletion ? formatPercent(developmentCompletion.average_progress) : '-'} />
              </Stack>
            </Stack>
          </Paper>
        </Grid>
      </Grid>

      <Grid container spacing={2}>
        <Grid item xs={12} md={6}>
          <Paper className="table-panel" variant="outlined">
            <Stack spacing={2}>
              <Box>
                <Typography variant="h5" component="h3">
                  Performance rating distribution
                </Typography>
                <Typography color="text.secondary">
                  Count of reviews at each rating level.
                </Typography>
              </Box>
              <Stack spacing={1.5}>
                {ratingDistribution.map((item) => (
                  <InsightBar key={item.rating} label={`${item.rating} stars`} value={item.count} max={maxRatingCount} />
                ))}
                {!ratingDistribution.length && (
                  <EmptyState>No review ratings available.</EmptyState>
                )}
              </Stack>
            </Stack>
          </Paper>
        </Grid>

        <Grid item xs={12} md={6}>
          <Paper className="table-panel" variant="outlined">
            <Stack spacing={2}>
              <Box>
                <Typography variant="h5" component="h3">
                  Skill distribution
                </Typography>
                <Typography color="text.secondary">
                  Competency coverage by assessed level.
                </Typography>
              </Box>
              <Stack spacing={1.25}>
                {skillDistribution.slice(0, 8).map((item) => (
                  <InsightBar
                    key={`${item.competency}-${item.level}`}
                    label={`${item.competency} · ${levelLabels[item.level] || item.level}`}
                    value={item.employee_count}
                    max={maxSkillCount}
                  />
                ))}
                {!skillDistribution.length && (
                  <EmptyState>No skill distribution data available.</EmptyState>
                )}
              </Stack>
            </Stack>
          </Paper>
        </Grid>
      </Grid>

      <Stack spacing={2}>
        <Stack direction={{ xs: 'column', md: 'row' }} spacing={2} justifyContent="space-between">
          <Box>
            <Typography variant="h5" component="h3">
              Core modules
            </Typography>
            <Typography color="text.secondary">
              These areas map directly to the workshop requirements and backend tables.
            </Typography>
          </Box>
          <TextField
            label="Search modules"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            size="small"
          />
        </Stack>

        <Grid container spacing={2}>
          {filteredModules.map((item) => (
            <Grid item xs={12} md={6} key={item.title}>
              <Paper
                className="module-card"
                variant="outlined"
                onClick={() => item.view && onNavigate(item.view)}
                role={item.view ? 'button' : undefined}
              >
                <Stack direction="row" spacing={2}>
                  <Box className="module-icon">{item.icon}</Box>
                  <Box>
                    <Typography variant="h6">{item.title}</Typography>
                    <Typography color="text.secondary">{item.description}</Typography>
                  </Box>
                </Stack>
              </Paper>
            </Grid>
          ))}
        </Grid>
      </Stack>
    </Stack>
  )
}

export default DashboardPage
