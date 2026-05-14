import { useCallback, useEffect, useMemo, useState } from 'react'
import {
  Alert,
  Box,
  Button,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  FormControl,
  IconButton,
  InputLabel,
  LinearProgress,
  MenuItem,
  Paper,
  Select,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TablePagination,
  TableRow,
  TextField,
  Typography,
} from '@mui/material'
import AddIcon from '@mui/icons-material/Add'
import ArrowBackIcon from '@mui/icons-material/ArrowBack'
import DeleteIcon from '@mui/icons-material/Delete'
import EditIcon from '@mui/icons-material/Edit'
import SearchIcon from '@mui/icons-material/Search'
import {
  createDevelopmentPlan,
  createTrainingRecord,
  deleteDevelopmentPlan,
  deleteTrainingRecord,
  getDevelopmentPlans,
  getEmployees,
  getTrainingRecords,
  updateDevelopmentPlan,
  updateTrainingRecord,
} from '../services/api'

const emptyPlan = {
  employee_id: '',
  title: '',
  career_goal: '',
  status: 'active',
  start_date: '',
  target_date: '',
  progress_percent: 0,
  completed_at: '',
}

const emptyTraining = {
  employee_id: '',
  course_id: 1,
  status: 'planned',
  due_date: '',
  completed_at: '',
  score: '',
  notes: '',
}

function employeeLabel(employee) {
  if (!employee) return 'Unknown employee'
  return `${employee.first_name} ${employee.last_name}`
}

function TrainingDevelopmentPage({ session, onBack, onNotify }) {
  const canManage = ['manager', 'hr_admin'].includes(session.user.role)
  const [employees, setEmployees] = useState([])
  const [plans, setPlans] = useState([])
  const [trainingRecords, setTrainingRecords] = useState([])
  const [planTotal, setPlanTotal] = useState(0)
  const [trainingTotal, setTrainingTotal] = useState(0)
  const [planPage, setPlanPage] = useState(0)
  const [trainingPage, setTrainingPage] = useState(0)
  const [pageSize, setPageSize] = useState(10)
  const [searchInput, setSearchInput] = useState('')
  const [search, setSearch] = useState('')
  const [employeeFilter, setEmployeeFilter] = useState('')
  const [statusFilter, setStatusFilter] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState('')
  const [planDialogOpen, setPlanDialogOpen] = useState(false)
  const [trainingDialogOpen, setTrainingDialogOpen] = useState(false)
  const [editingPlan, setEditingPlan] = useState(null)
  const [editingTraining, setEditingTraining] = useState(null)
  const [planForm, setPlanForm] = useState(emptyPlan)
  const [trainingForm, setTrainingForm] = useState(emptyTraining)
  const [deleteTarget, setDeleteTarget] = useState(null)

  const employeesById = useMemo(() => new Map(employees.map((employee) => [employee.id, employee])), [employees])

  const loadEmployees = useCallback(async () => {
    try {
      const response = await getEmployees(session.access_token, { page_size: 100 })
      setEmployees(response.items)
    } catch (err) {
      setError(err.message)
    }
  }, [session.access_token])

  const loadRecords = useCallback(async () => {
    setIsLoading(true)
    setError('')
    try {
      const [planResponse, trainingResponse] = await Promise.all([
        getDevelopmentPlans(session.access_token, {
          page: planPage + 1,
          page_size: pageSize,
          employee_id: employeeFilter,
          status: statusFilter,
          search,
        }),
        getTrainingRecords(session.access_token, {
          page: trainingPage + 1,
          page_size: pageSize,
          employee_id: employeeFilter,
          status: statusFilter,
        }),
      ])
      setPlans(planResponse.items)
      setPlanTotal(planResponse.total)
      setTrainingRecords(trainingResponse.items)
      setTrainingTotal(trainingResponse.total)
    } catch (err) {
      setError(err.message)
    } finally {
      setIsLoading(false)
    }
  }, [employeeFilter, pageSize, planPage, search, session.access_token, statusFilter, trainingPage])

  useEffect(() => {
    // Fetching lookup data on page entry keeps form employee selections current.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    loadEmployees()
  }, [loadEmployees])

  useEffect(() => {
    // Fetching server data after pagination/filter changes is the intended page synchronization point.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    loadRecords()
  }, [loadRecords])

  function applySearch(event) {
    event.preventDefault()
    setPlanPage(0)
    setTrainingPage(0)
    setSearch(searchInput)
  }

  function openPlanDialog(plan = null) {
    setEditingPlan(plan)
    setPlanForm(plan ? {
      employee_id: plan.employee_id,
      title: plan.title,
      career_goal: plan.career_goal || '',
      status: plan.status,
      start_date: plan.start_date || '',
      target_date: plan.target_date || '',
      progress_percent: plan.progress_percent,
      completed_at: plan.completed_at || '',
    } : emptyPlan)
    setPlanDialogOpen(true)
  }

  function openTrainingDialog(record = null) {
    setEditingTraining(record)
    setTrainingForm(record ? {
      employee_id: record.employee_id,
      course_id: record.course_id,
      status: record.status,
      due_date: record.due_date || '',
      completed_at: record.completed_at || '',
      score: record.score ?? '',
      notes: record.notes || '',
    } : emptyTraining)
    setTrainingDialogOpen(true)
  }

  async function savePlan(event) {
    event.preventDefault()
    setError('')
    const payload = {
      employee_id: Number(planForm.employee_id),
      title: planForm.title,
      career_goal: planForm.career_goal || null,
      status: planForm.status,
      start_date: planForm.start_date || null,
      target_date: planForm.target_date || null,
      progress_percent: Number(planForm.progress_percent),
      completed_at: planForm.completed_at || null,
    }
    try {
      if (editingPlan) {
        await updateDevelopmentPlan(session.access_token, editingPlan.id, payload)
        onNotify?.('Development plan updated')
      } else {
        await createDevelopmentPlan(session.access_token, payload)
        onNotify?.('Development plan created')
      }
      setPlanDialogOpen(false)
      await loadRecords()
    } catch (err) {
      setError(err.message)
    }
  }

  async function saveTraining(event) {
    event.preventDefault()
    setError('')
    const payload = {
      employee_id: Number(trainingForm.employee_id),
      course_id: Number(trainingForm.course_id),
      status: trainingForm.status,
      due_date: trainingForm.due_date || null,
      completed_at: trainingForm.completed_at || null,
      score: trainingForm.score === '' ? null : Number(trainingForm.score),
      notes: trainingForm.notes || null,
    }
    try {
      if (editingTraining) {
        await updateTrainingRecord(session.access_token, editingTraining.id, payload)
        onNotify?.('Training record updated')
      } else {
        await createTrainingRecord(session.access_token, payload)
        onNotify?.('Training record created')
      }
      setTrainingDialogOpen(false)
      await loadRecords()
    } catch (err) {
      setError(err.message)
    }
  }

  async function confirmDelete() {
    if (!deleteTarget) return
    setError('')
    try {
      if (deleteTarget.type === 'plan') {
        await deleteDevelopmentPlan(session.access_token, deleteTarget.record.id)
        onNotify?.('Development plan deleted')
      } else {
        await deleteTrainingRecord(session.access_token, deleteTarget.record.id)
        onNotify?.('Training record deleted')
      }
      setDeleteTarget(null)
      await loadRecords()
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <Stack spacing={3}>
      <Paper className="hero-panel" variant="outlined">
        <Stack spacing={2}>
          <Stack direction={{ xs: 'column', md: 'row' }} spacing={2} justifyContent="space-between">
            <Box>
              <Button startIcon={<ArrowBackIcon />} onClick={onBack} size="small">Dashboard</Button>
              <Typography variant="h4" component="h2">Training & Development</Typography>
              <Typography color="text.secondary">Track growth plans, training completion, progress, and due dates.</Typography>
            </Box>
            {canManage && (
              <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1}>
                <Button variant="outlined" startIcon={<AddIcon />} onClick={() => openPlanDialog()}>Add plan</Button>
                <Button variant="contained" startIcon={<AddIcon />} onClick={() => openTrainingDialog()}>Add training</Button>
              </Stack>
            )}
          </Stack>
          <Stack component="form" onSubmit={applySearch} direction={{ xs: 'column', md: 'row' }} spacing={2}>
            <TextField label="Search plans" value={searchInput} onChange={(event) => setSearchInput(event.target.value)} size="small" fullWidth />
            <FormControl size="small" className="status-filter">
              <InputLabel>Employee</InputLabel>
              <Select label="Employee" value={employeeFilter} onChange={(event) => { setPlanPage(0); setTrainingPage(0); setEmployeeFilter(event.target.value) }}>
                <MenuItem value="">All</MenuItem>
                {employees.map((employee) => <MenuItem value={employee.id} key={employee.id}>{employeeLabel(employee)}</MenuItem>)}
              </Select>
            </FormControl>
            <FormControl size="small" className="status-filter">
              <InputLabel>Status</InputLabel>
              <Select label="Status" value={statusFilter} onChange={(event) => { setPlanPage(0); setTrainingPage(0); setStatusFilter(event.target.value) }}>
                <MenuItem value="">All</MenuItem>
                <MenuItem value="active">Active</MenuItem>
                <MenuItem value="completed">Completed</MenuItem>
                <MenuItem value="planned">Planned</MenuItem>
                <MenuItem value="in_progress">In progress</MenuItem>
              </Select>
            </FormControl>
            <Button type="submit" variant="outlined" startIcon={<SearchIcon />}>Search</Button>
          </Stack>
        </Stack>
      </Paper>

      {error && <Alert severity="error">{error}</Alert>}

      <Paper variant="outlined" className="table-panel">
        <Stack spacing={1}>
          <Typography variant="h6">Development plans ({planTotal})</Typography>
          {isLoading && <LinearProgress />}
          <TableContainer>
            <Table size="small">
              <TableHead>
                <TableRow>
                  <TableCell>Employee</TableCell>
                  <TableCell>Plan</TableCell>
                  <TableCell>Status</TableCell>
                  <TableCell>Progress</TableCell>
                  <TableCell>Target</TableCell>
                  <TableCell align="right">Actions</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {plans.map((plan) => (
                  <TableRow key={plan.id} hover>
                    <TableCell>{employeeLabel(employeesById.get(plan.employee_id))}</TableCell>
                    <TableCell>
                      <Typography fontWeight={700}>{plan.title}</Typography>
                      <Typography variant="caption" color="text.secondary">{plan.career_goal || '-'}</Typography>
                    </TableCell>
                    <TableCell>{plan.status.replace('_', ' ')}</TableCell>
                    <TableCell>
                      <Stack spacing={0.5}>
                        <LinearProgress variant="determinate" value={plan.progress_percent} />
                        <Typography variant="caption">{plan.progress_percent}%</Typography>
                      </Stack>
                    </TableCell>
                    <TableCell>{plan.target_date || '-'}</TableCell>
                    <TableCell align="right">
                      {canManage ? (
                        <Stack direction="row" spacing={0.5} justifyContent="flex-end">
                          <IconButton aria-label="Edit plan" onClick={() => openPlanDialog(plan)}><EditIcon fontSize="small" /></IconButton>
                          <IconButton aria-label="Delete plan" onClick={() => setDeleteTarget({ type: 'plan', record: plan })}><DeleteIcon fontSize="small" /></IconButton>
                        </Stack>
                      ) : <Typography variant="caption" color="text.secondary">View only</Typography>}
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </TableContainer>
          <TablePagination component="div" count={planTotal} page={planPage} rowsPerPage={pageSize} onPageChange={(_, nextPage) => setPlanPage(nextPage)} onRowsPerPageChange={(event) => { setPlanPage(0); setTrainingPage(0); setPageSize(Number(event.target.value)) }} rowsPerPageOptions={[5, 10, 25]} />
        </Stack>
      </Paper>

      <Paper variant="outlined" className="table-panel">
        <Stack spacing={1}>
          <Typography variant="h6">Training records ({trainingTotal})</Typography>
          <TableContainer>
            <Table size="small">
              <TableHead>
                <TableRow>
                  <TableCell>Employee</TableCell>
                  <TableCell>Course ID</TableCell>
                  <TableCell>Status</TableCell>
                  <TableCell>Due</TableCell>
                  <TableCell>Completed</TableCell>
                  <TableCell>Score</TableCell>
                  <TableCell align="right">Actions</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {trainingRecords.map((record) => (
                  <TableRow key={record.id} hover>
                    <TableCell>{employeeLabel(employeesById.get(record.employee_id))}</TableCell>
                    <TableCell>{record.course_id}</TableCell>
                    <TableCell>{record.status.replace('_', ' ')}</TableCell>
                    <TableCell>{record.due_date || '-'}</TableCell>
                    <TableCell>{record.completed_at || '-'}</TableCell>
                    <TableCell>{record.score ?? '-'}</TableCell>
                    <TableCell align="right">
                      {canManage ? (
                        <Stack direction="row" spacing={0.5} justifyContent="flex-end">
                          <IconButton aria-label="Edit training" onClick={() => openTrainingDialog(record)}><EditIcon fontSize="small" /></IconButton>
                          <IconButton aria-label="Delete training" onClick={() => setDeleteTarget({ type: 'training', record })}><DeleteIcon fontSize="small" /></IconButton>
                        </Stack>
                      ) : <Typography variant="caption" color="text.secondary">View only</Typography>}
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </TableContainer>
          <TablePagination component="div" count={trainingTotal} page={trainingPage} rowsPerPage={pageSize} onPageChange={(_, nextPage) => setTrainingPage(nextPage)} onRowsPerPageChange={(event) => { setTrainingPage(0); setPlanPage(0); setPageSize(Number(event.target.value)) }} rowsPerPageOptions={[5, 10, 25]} />
        </Stack>
      </Paper>

      <Dialog open={planDialogOpen} onClose={() => setPlanDialogOpen(false)} fullWidth maxWidth="md">
        <Box component="form" onSubmit={savePlan}>
          <DialogTitle>{editingPlan ? 'Edit development plan' : 'Add development plan'}</DialogTitle>
          <DialogContent>
            <Stack spacing={2} sx={{ pt: 1 }}>
              <FormControl fullWidth required disabled={Boolean(editingPlan)}>
                <InputLabel>Employee</InputLabel>
                <Select label="Employee" value={planForm.employee_id} onChange={(event) => setPlanForm({ ...planForm, employee_id: event.target.value })}>
                  {employees.map((employee) => <MenuItem value={employee.id} key={employee.id}>{employeeLabel(employee)}</MenuItem>)}
                </Select>
              </FormControl>
              <TextField label="Title" value={planForm.title} onChange={(event) => setPlanForm({ ...planForm, title: event.target.value })} required fullWidth />
              <TextField label="Career goal" value={planForm.career_goal} onChange={(event) => setPlanForm({ ...planForm, career_goal: event.target.value })} multiline minRows={3} fullWidth />
              <Stack direction={{ xs: 'column', md: 'row' }} spacing={2}>
                <FormControl fullWidth>
                  <InputLabel>Status</InputLabel>
                  <Select label="Status" value={planForm.status} onChange={(event) => setPlanForm({ ...planForm, status: event.target.value })}>
                    <MenuItem value="active">Active</MenuItem>
                    <MenuItem value="paused">Paused</MenuItem>
                    <MenuItem value="completed">Completed</MenuItem>
                    <MenuItem value="cancelled">Cancelled</MenuItem>
                  </Select>
                </FormControl>
                <TextField label="Progress %" type="number" value={planForm.progress_percent} onChange={(event) => setPlanForm({ ...planForm, progress_percent: event.target.value })} inputProps={{ min: 0, max: 100 }} fullWidth />
              </Stack>
              <Stack direction={{ xs: 'column', md: 'row' }} spacing={2}>
                <TextField label="Start date" type="date" value={planForm.start_date} onChange={(event) => setPlanForm({ ...planForm, start_date: event.target.value })} InputLabelProps={{ shrink: true }} fullWidth />
                <TextField label="Target date" type="date" value={planForm.target_date} onChange={(event) => setPlanForm({ ...planForm, target_date: event.target.value })} InputLabelProps={{ shrink: true }} fullWidth />
                <TextField label="Completed date" type="date" value={planForm.completed_at} onChange={(event) => setPlanForm({ ...planForm, completed_at: event.target.value })} InputLabelProps={{ shrink: true }} fullWidth />
              </Stack>
            </Stack>
          </DialogContent>
          <DialogActions>
            <Button onClick={() => setPlanDialogOpen(false)}>Cancel</Button>
            <Button type="submit" variant="contained">{editingPlan ? 'Save changes' : 'Create plan'}</Button>
          </DialogActions>
        </Box>
      </Dialog>

      <Dialog open={trainingDialogOpen} onClose={() => setTrainingDialogOpen(false)} fullWidth maxWidth="md">
        <Box component="form" onSubmit={saveTraining}>
          <DialogTitle>{editingTraining ? 'Edit training record' : 'Add training record'}</DialogTitle>
          <DialogContent>
            <Stack spacing={2} sx={{ pt: 1 }}>
              <FormControl fullWidth required disabled={Boolean(editingTraining)}>
                <InputLabel>Employee</InputLabel>
                <Select label="Employee" value={trainingForm.employee_id} onChange={(event) => setTrainingForm({ ...trainingForm, employee_id: event.target.value })}>
                  {employees.map((employee) => <MenuItem value={employee.id} key={employee.id}>{employeeLabel(employee)}</MenuItem>)}
                </Select>
              </FormControl>
              <Stack direction={{ xs: 'column', md: 'row' }} spacing={2}>
                <TextField label="Course ID" type="number" value={trainingForm.course_id} onChange={(event) => setTrainingForm({ ...trainingForm, course_id: event.target.value })} required fullWidth />
                <FormControl fullWidth>
                  <InputLabel>Status</InputLabel>
                  <Select label="Status" value={trainingForm.status} onChange={(event) => setTrainingForm({ ...trainingForm, status: event.target.value })}>
                    <MenuItem value="planned">Planned</MenuItem>
                    <MenuItem value="in_progress">In progress</MenuItem>
                    <MenuItem value="completed">Completed</MenuItem>
                    <MenuItem value="cancelled">Cancelled</MenuItem>
                  </Select>
                </FormControl>
              </Stack>
              <Stack direction={{ xs: 'column', md: 'row' }} spacing={2}>
                <TextField label="Due date" type="date" value={trainingForm.due_date} onChange={(event) => setTrainingForm({ ...trainingForm, due_date: event.target.value })} InputLabelProps={{ shrink: true }} fullWidth />
                <TextField label="Completed date" type="date" value={trainingForm.completed_at} onChange={(event) => setTrainingForm({ ...trainingForm, completed_at: event.target.value })} InputLabelProps={{ shrink: true }} fullWidth />
                <TextField label="Score" type="number" value={trainingForm.score} onChange={(event) => setTrainingForm({ ...trainingForm, score: event.target.value })} inputProps={{ min: 0, max: 100 }} fullWidth />
              </Stack>
              <TextField label="Notes" value={trainingForm.notes} onChange={(event) => setTrainingForm({ ...trainingForm, notes: event.target.value })} multiline minRows={3} fullWidth />
            </Stack>
          </DialogContent>
          <DialogActions>
            <Button onClick={() => setTrainingDialogOpen(false)}>Cancel</Button>
            <Button type="submit" variant="contained">{editingTraining ? 'Save changes' : 'Create training'}</Button>
          </DialogActions>
        </Box>
      </Dialog>

      <Dialog open={Boolean(deleteTarget)} onClose={() => setDeleteTarget(null)}>
        <DialogTitle>Delete record?</DialogTitle>
        <DialogContent><Typography>This removes the selected training or development record.</Typography></DialogContent>
        <DialogActions>
          <Button onClick={() => setDeleteTarget(null)}>Cancel</Button>
          <Button color="error" variant="contained" onClick={confirmDelete}>Delete</Button>
        </DialogActions>
      </Dialog>
    </Stack>
  )
}

export default TrainingDevelopmentPage
