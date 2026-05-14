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
  createCompetency,
  createEmployeeSkill,
  deleteCompetency,
  deleteEmployeeSkill,
  getCompetencies,
  getEmployees,
  getEmployeeSkills,
  updateCompetency,
  updateEmployeeSkill,
} from '../services/api'

const levels = [
  { value: 1, label: 'Beginner' },
  { value: 2, label: 'Intermediate' },
  { value: 3, label: 'Advanced' },
  { value: 4, label: 'Expert' },
]

const emptyCompetency = {
  name: '',
  category: '',
  description: '',
  target_level: 2,
}

const emptySkill = {
  employee_id: '',
  competency_id: '',
  current_level: 1,
  target_level: 2,
  assessed_at: '',
}

function levelLabel(value) {
  return levels.find((level) => level.value === Number(value))?.label || 'Unknown'
}

function employeeLabel(employee) {
  if (!employee) return 'Unknown employee'
  return `${employee.first_name} ${employee.last_name}`
}

function SkillsPage({ session, onBack, onNotify }) {
  const canManageCatalog = session.user.role === 'hr_admin'
  const canManageSkills = ['manager', 'hr_admin'].includes(session.user.role)
  const [competencies, setCompetencies] = useState([])
  const [employeeSkills, setEmployeeSkills] = useState([])
  const [employees, setEmployees] = useState([])
  const [competencyTotal, setCompetencyTotal] = useState(0)
  const [skillTotal, setSkillTotal] = useState(0)
  const [competencyPage, setCompetencyPage] = useState(0)
  const [skillPage, setSkillPage] = useState(0)
  const [pageSize, setPageSize] = useState(10)
  const [searchInput, setSearchInput] = useState('')
  const [search, setSearch] = useState('')
  const [employeeFilter, setEmployeeFilter] = useState('')
  const [levelFilter, setLevelFilter] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState('')
  const [competencyDialogOpen, setCompetencyDialogOpen] = useState(false)
  const [skillDialogOpen, setSkillDialogOpen] = useState(false)
  const [editingCompetency, setEditingCompetency] = useState(null)
  const [editingSkill, setEditingSkill] = useState(null)
  const [competencyForm, setCompetencyForm] = useState(emptyCompetency)
  const [skillForm, setSkillForm] = useState(emptySkill)
  const [deleteTarget, setDeleteTarget] = useState(null)

  const employeesById = useMemo(() => new Map(employees.map((employee) => [employee.id, employee])), [employees])
  const competenciesById = useMemo(
    () => new Map(competencies.map((competency) => [competency.id, competency])),
    [competencies],
  )

  const loadLookups = useCallback(async () => {
    try {
      const [employeeResponse, competencyResponse] = await Promise.all([
        getEmployees(session.access_token, { page_size: 100 }),
        getCompetencies(session.access_token, { page_size: 100 }),
      ])
      setEmployees(employeeResponse.items)
      setCompetencies(competencyResponse.items)
      setCompetencyTotal(competencyResponse.total)
    } catch (err) {
      setError(err.message)
    }
  }, [session.access_token])

  const loadSkills = useCallback(async () => {
    setIsLoading(true)
    setError('')
    try {
      const [competencyResponse, skillResponse] = await Promise.all([
        getCompetencies(session.access_token, {
          page: competencyPage + 1,
          page_size: pageSize,
          search,
        }),
        getEmployeeSkills(session.access_token, {
          page: skillPage + 1,
          page_size: pageSize,
          employee_id: employeeFilter,
          level: levelFilter,
        }),
      ])
      setCompetencies(competencyResponse.items)
      setCompetencyTotal(competencyResponse.total)
      setEmployeeSkills(skillResponse.items)
      setSkillTotal(skillResponse.total)
    } catch (err) {
      setError(err.message)
    } finally {
      setIsLoading(false)
    }
  }, [competencyPage, employeeFilter, levelFilter, pageSize, search, session.access_token, skillPage])

  useEffect(() => {
    // Fetching lookup data on page entry keeps form selections aligned with the backend.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    loadLookups()
  }, [loadLookups])

  useEffect(() => {
    // Fetching server data after pagination/filter changes is the intended page synchronization point.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    loadSkills()
  }, [loadSkills])

  function applySearch(event) {
    event.preventDefault()
    setCompetencyPage(0)
    setSkillPage(0)
    setSearch(searchInput)
  }

  function openCompetencyDialog(competency = null) {
    setEditingCompetency(competency)
    setCompetencyForm(competency || emptyCompetency)
    setCompetencyDialogOpen(true)
  }

  function openSkillDialog(skill = null) {
    setEditingSkill(skill)
    setSkillForm(skill ? {
      employee_id: skill.employee_id,
      competency_id: skill.competency_id,
      current_level: skill.current_level,
      target_level: skill.target_level,
      assessed_at: skill.assessed_at || '',
    } : emptySkill)
    setSkillDialogOpen(true)
  }

  async function saveCompetency(event) {
    event.preventDefault()
    setError('')
    try {
      if (editingCompetency) {
        await updateCompetency(session.access_token, editingCompetency.id, competencyForm)
        onNotify?.('Competency updated')
      } else {
        await createCompetency(session.access_token, competencyForm)
        onNotify?.('Competency created')
      }
      setCompetencyDialogOpen(false)
      await loadSkills()
    } catch (err) {
      setError(err.message)
    }
  }

  async function saveSkill(event) {
    event.preventDefault()
    setError('')
    const payload = {
      employee_id: Number(skillForm.employee_id),
      competency_id: Number(skillForm.competency_id),
      current_level: Number(skillForm.current_level),
      target_level: Number(skillForm.target_level),
      assessed_at: skillForm.assessed_at || null,
    }
    try {
      if (editingSkill) {
        await updateEmployeeSkill(session.access_token, editingSkill.id, {
          current_level: payload.current_level,
          target_level: payload.target_level,
          assessed_at: payload.assessed_at,
        })
        onNotify?.('Employee skill updated')
      } else {
        await createEmployeeSkill(session.access_token, payload)
        onNotify?.('Employee skill assigned')
      }
      setSkillDialogOpen(false)
      await loadSkills()
    } catch (err) {
      setError(err.message)
    }
  }

  async function confirmDelete() {
    if (!deleteTarget) return
    setError('')
    try {
      if (deleteTarget.type === 'competency') {
        await deleteCompetency(session.access_token, deleteTarget.record.id)
        onNotify?.('Competency deleted')
      } else {
        await deleteEmployeeSkill(session.access_token, deleteTarget.record.id)
        onNotify?.('Employee skill removed')
      }
      setDeleteTarget(null)
      await loadSkills()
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
              <Button startIcon={<ArrowBackIcon />} onClick={onBack} size="small">
                Dashboard
              </Button>
              <Typography variant="h4" component="h2">
                Skills & Competencies
              </Typography>
              <Typography color="text.secondary">
                Maintain the skill catalog and track employee proficiency levels.
              </Typography>
            </Box>
            <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1}>
              {canManageCatalog && <Button variant="outlined" startIcon={<AddIcon />} onClick={() => openCompetencyDialog()}>Add competency</Button>}
              {canManageSkills && <Button variant="contained" startIcon={<AddIcon />} onClick={() => openSkillDialog()}>Assign skill</Button>}
            </Stack>
          </Stack>

          <Stack component="form" onSubmit={applySearch} direction={{ xs: 'column', md: 'row' }} spacing={2}>
            <TextField label="Search competencies" value={searchInput} onChange={(event) => setSearchInput(event.target.value)} size="small" fullWidth />
            <FormControl size="small" className="status-filter">
              <InputLabel>Employee</InputLabel>
              <Select label="Employee" value={employeeFilter} onChange={(event) => { setSkillPage(0); setEmployeeFilter(event.target.value) }}>
                <MenuItem value="">All</MenuItem>
                {employees.map((employee) => <MenuItem value={employee.id} key={employee.id}>{employeeLabel(employee)}</MenuItem>)}
              </Select>
            </FormControl>
            <FormControl size="small" className="status-filter">
              <InputLabel>Level</InputLabel>
              <Select label="Level" value={levelFilter} onChange={(event) => { setSkillPage(0); setLevelFilter(event.target.value) }}>
                <MenuItem value="">All</MenuItem>
                {levels.map((level) => <MenuItem value={level.value} key={level.value}>{level.label}</MenuItem>)}
              </Select>
            </FormControl>
            <Button type="submit" variant="outlined" startIcon={<SearchIcon />}>Search</Button>
          </Stack>
        </Stack>
      </Paper>

      {error && <Alert severity="error">{error}</Alert>}

      <Paper variant="outlined" className="table-panel">
        <Stack spacing={1}>
          <Typography variant="h6">Competencies ({competencyTotal})</Typography>
          {isLoading && <LinearProgress />}
          <TableContainer>
            <Table size="small">
              <TableHead>
                <TableRow>
                  <TableCell>Name</TableCell>
                  <TableCell>Category</TableCell>
                  <TableCell>Target level</TableCell>
                  <TableCell>Description</TableCell>
                  <TableCell align="right">Actions</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {competencies.map((competency) => (
                  <TableRow key={competency.id} hover>
                    <TableCell>{competency.name}</TableCell>
                    <TableCell>{competency.category}</TableCell>
                    <TableCell>{levelLabel(competency.target_level)}</TableCell>
                    <TableCell>{competency.description || '-'}</TableCell>
                    <TableCell align="right">
                      {canManageCatalog ? (
                        <Stack direction="row" spacing={0.5} justifyContent="flex-end">
                          <IconButton aria-label="Edit competency" onClick={() => openCompetencyDialog(competency)}><EditIcon fontSize="small" /></IconButton>
                          <IconButton aria-label="Delete competency" onClick={() => setDeleteTarget({ type: 'competency', record: competency })}><DeleteIcon fontSize="small" /></IconButton>
                        </Stack>
                      ) : <Typography variant="caption" color="text.secondary">View only</Typography>}
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </TableContainer>
          <TablePagination component="div" count={competencyTotal} page={competencyPage} rowsPerPage={pageSize} onPageChange={(_, nextPage) => setCompetencyPage(nextPage)} onRowsPerPageChange={(event) => { setCompetencyPage(0); setSkillPage(0); setPageSize(Number(event.target.value)) }} rowsPerPageOptions={[5, 10, 25]} />
        </Stack>
      </Paper>

      <Paper variant="outlined" className="table-panel">
        <Stack spacing={1}>
          <Typography variant="h6">Employee skills ({skillTotal})</Typography>
          <TableContainer>
            <Table size="small">
              <TableHead>
                <TableRow>
                  <TableCell>Employee</TableCell>
                  <TableCell>Competency</TableCell>
                  <TableCell>Current level</TableCell>
                  <TableCell>Target level</TableCell>
                  <TableCell>Assessed</TableCell>
                  <TableCell align="right">Actions</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {employeeSkills.map((skill) => (
                  <TableRow key={skill.id} hover>
                    <TableCell>{employeeLabel(employeesById.get(skill.employee_id))}</TableCell>
                    <TableCell>{competenciesById.get(skill.competency_id)?.name || `#${skill.competency_id}`}</TableCell>
                    <TableCell>{levelLabel(skill.current_level)}</TableCell>
                    <TableCell>{levelLabel(skill.target_level)}</TableCell>
                    <TableCell>{skill.assessed_at}</TableCell>
                    <TableCell align="right">
                      {canManageSkills ? (
                        <Stack direction="row" spacing={0.5} justifyContent="flex-end">
                          <IconButton aria-label="Edit skill" onClick={() => openSkillDialog(skill)}><EditIcon fontSize="small" /></IconButton>
                          <IconButton aria-label="Delete skill" onClick={() => setDeleteTarget({ type: 'skill', record: skill })}><DeleteIcon fontSize="small" /></IconButton>
                        </Stack>
                      ) : <Typography variant="caption" color="text.secondary">View only</Typography>}
                    </TableCell>
                  </TableRow>
                ))}
                {!employeeSkills.length && !isLoading && (
                  <TableRow><TableCell colSpan={6}><Typography color="text.secondary">No employee skills found.</Typography></TableCell></TableRow>
                )}
              </TableBody>
            </Table>
          </TableContainer>
          <TablePagination component="div" count={skillTotal} page={skillPage} rowsPerPage={pageSize} onPageChange={(_, nextPage) => setSkillPage(nextPage)} onRowsPerPageChange={(event) => { setSkillPage(0); setCompetencyPage(0); setPageSize(Number(event.target.value)) }} rowsPerPageOptions={[5, 10, 25]} />
        </Stack>
      </Paper>

      <Dialog open={competencyDialogOpen} onClose={() => setCompetencyDialogOpen(false)} fullWidth maxWidth="sm">
        <Box component="form" onSubmit={saveCompetency}>
          <DialogTitle>{editingCompetency ? 'Edit competency' : 'Add competency'}</DialogTitle>
          <DialogContent>
            <Stack spacing={2} sx={{ pt: 1 }}>
              <TextField label="Name" value={competencyForm.name} onChange={(event) => setCompetencyForm({ ...competencyForm, name: event.target.value })} required fullWidth />
              <TextField label="Category" value={competencyForm.category} onChange={(event) => setCompetencyForm({ ...competencyForm, category: event.target.value })} required fullWidth />
              <FormControl fullWidth>
                <InputLabel>Target level</InputLabel>
                <Select label="Target level" value={competencyForm.target_level} onChange={(event) => setCompetencyForm({ ...competencyForm, target_level: Number(event.target.value) })}>
                  {levels.map((level) => <MenuItem value={level.value} key={level.value}>{level.label}</MenuItem>)}
                </Select>
              </FormControl>
              <TextField label="Description" value={competencyForm.description || ''} onChange={(event) => setCompetencyForm({ ...competencyForm, description: event.target.value })} multiline minRows={3} fullWidth />
            </Stack>
          </DialogContent>
          <DialogActions>
            <Button onClick={() => setCompetencyDialogOpen(false)}>Cancel</Button>
            <Button type="submit" variant="contained">{editingCompetency ? 'Save changes' : 'Create competency'}</Button>
          </DialogActions>
        </Box>
      </Dialog>

      <Dialog open={skillDialogOpen} onClose={() => setSkillDialogOpen(false)} fullWidth maxWidth="sm">
        <Box component="form" onSubmit={saveSkill}>
          <DialogTitle>{editingSkill ? 'Edit employee skill' : 'Assign employee skill'}</DialogTitle>
          <DialogContent>
            <Stack spacing={2} sx={{ pt: 1 }}>
              <FormControl fullWidth required disabled={Boolean(editingSkill)}>
                <InputLabel>Employee</InputLabel>
                <Select label="Employee" value={skillForm.employee_id} onChange={(event) => setSkillForm({ ...skillForm, employee_id: event.target.value })}>
                  {employees.map((employee) => <MenuItem value={employee.id} key={employee.id}>{employeeLabel(employee)}</MenuItem>)}
                </Select>
              </FormControl>
              <FormControl fullWidth required disabled={Boolean(editingSkill)}>
                <InputLabel>Competency</InputLabel>
                <Select label="Competency" value={skillForm.competency_id} onChange={(event) => setSkillForm({ ...skillForm, competency_id: event.target.value })}>
                  {competencies.map((competency) => <MenuItem value={competency.id} key={competency.id}>{competency.name}</MenuItem>)}
                </Select>
              </FormControl>
              <Stack direction={{ xs: 'column', md: 'row' }} spacing={2}>
                <FormControl fullWidth>
                  <InputLabel>Current level</InputLabel>
                  <Select label="Current level" value={skillForm.current_level} onChange={(event) => setSkillForm({ ...skillForm, current_level: Number(event.target.value) })}>
                    {levels.map((level) => <MenuItem value={level.value} key={level.value}>{level.label}</MenuItem>)}
                  </Select>
                </FormControl>
                <FormControl fullWidth>
                  <InputLabel>Target level</InputLabel>
                  <Select label="Target level" value={skillForm.target_level} onChange={(event) => setSkillForm({ ...skillForm, target_level: Number(event.target.value) })}>
                    {levels.map((level) => <MenuItem value={level.value} key={level.value}>{level.label}</MenuItem>)}
                  </Select>
                </FormControl>
              </Stack>
              <TextField label="Assessed date" type="date" value={skillForm.assessed_at} onChange={(event) => setSkillForm({ ...skillForm, assessed_at: event.target.value })} InputLabelProps={{ shrink: true }} fullWidth />
            </Stack>
          </DialogContent>
          <DialogActions>
            <Button onClick={() => setSkillDialogOpen(false)}>Cancel</Button>
            <Button type="submit" variant="contained">{editingSkill ? 'Save changes' : 'Assign skill'}</Button>
          </DialogActions>
        </Box>
      </Dialog>

      <Dialog open={Boolean(deleteTarget)} onClose={() => setDeleteTarget(null)}>
        <DialogTitle>Delete record?</DialogTitle>
        <DialogContent><Typography>This action removes the selected skills record.</Typography></DialogContent>
        <DialogActions>
          <Button onClick={() => setDeleteTarget(null)}>Cancel</Button>
          <Button color="error" variant="contained" onClick={confirmDelete}>Delete</Button>
        </DialogActions>
      </Dialog>
    </Stack>
  )
}

export default SkillsPage
