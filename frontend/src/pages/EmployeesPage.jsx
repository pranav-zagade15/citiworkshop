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
  createEmployee,
  deleteEmployee,
  getEmployees,
  updateEmployee,
} from '../services/api'

const emptyForm = {
  employee_number: '',
  first_name: '',
  last_name: '',
  email: '',
  title: '',
  department_id: '',
  manager_id: '',
  career_level: '',
  hire_date: '',
  status: 'active',
}

function normalizeEmployeePayload(form) {
  return {
    ...form,
    department_id: form.department_id ? Number(form.department_id) : null,
    manager_id: form.manager_id ? Number(form.manager_id) : null,
    career_level: form.career_level || null,
    hire_date: form.hire_date || null,
  }
}

function EmployeesPage({ session, onBack, onNotify }) {
  const canManage = session.user.role === 'hr_admin'
  const [employees, setEmployees] = useState([])
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(0)
  const [pageSize, setPageSize] = useState(10)
  const [searchInput, setSearchInput] = useState('')
  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState('')
  const [dialogOpen, setDialogOpen] = useState(false)
  const [editingEmployee, setEditingEmployee] = useState(null)
  const [form, setForm] = useState(emptyForm)
  const [deleteTarget, setDeleteTarget] = useState(null)

  const tableTitle = useMemo(() => {
    if (total === 1) return '1 employee'
    return `${total} employees`
  }, [total])

  const loadEmployees = useCallback(async () => {
    setIsLoading(true)
    setError('')

    try {
      const response = await getEmployees(session.access_token, {
        page: page + 1,
        page_size: pageSize,
        search,
        status: statusFilter,
      })
      setEmployees(response.items)
      setTotal(response.total)
    } catch (err) {
      setError(err.message)
    } finally {
      setIsLoading(false)
    }
  }, [page, pageSize, search, session.access_token, statusFilter])

  useEffect(() => {
    // Fetching server data after state changes is the intended page synchronization point.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    loadEmployees()
  }, [loadEmployees])

  function openCreateDialog() {
    setEditingEmployee(null)
    setForm(emptyForm)
    setDialogOpen(true)
  }

  function openEditDialog(employee) {
    setEditingEmployee(employee)
    setForm({
      employee_number: employee.employee_number,
      first_name: employee.first_name,
      last_name: employee.last_name,
      email: employee.email,
      title: employee.title,
      department_id: employee.department_id || '',
      manager_id: employee.manager_id || '',
      career_level: employee.career_level || '',
      hire_date: employee.hire_date || '',
      status: employee.status,
    })
    setDialogOpen(true)
  }

  function updateForm(field, value) {
    setForm((current) => ({ ...current, [field]: value }))
  }

  async function handleSubmit(event) {
    event.preventDefault()
    setError('')

    try {
      const payload = normalizeEmployeePayload(form)
      if (editingEmployee) {
        await updateEmployee(session.access_token, editingEmployee.id, payload)
        onNotify?.('Employee updated')
      } else {
        await createEmployee(session.access_token, payload)
        onNotify?.('Employee created')
      }
      setDialogOpen(false)
      await loadEmployees()
    } catch (err) {
      setError(err.message)
    }
  }

  async function handleDeleteConfirmed() {
    if (!deleteTarget) return
    setError('')

    try {
      await deleteEmployee(session.access_token, deleteTarget.id)
      setDeleteTarget(null)
      onNotify?.('Employee deleted')
      await loadEmployees()
    } catch (err) {
      setError(err.message)
    }
  }

  function applySearch(event) {
    event.preventDefault()
    setPage(0)
    setSearch(searchInput)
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
                Employee Management
              </Typography>
              <Typography color="text.secondary">
                Manage employee records used by reviews, development plans, skills, and training.
              </Typography>
            </Box>
            {canManage && (
              <Button variant="contained" startIcon={<AddIcon />} onClick={openCreateDialog}>
                Add employee
              </Button>
            )}
          </Stack>

          <Stack
            component="form"
            onSubmit={applySearch}
            direction={{ xs: 'column', md: 'row' }}
            spacing={2}
          >
            <TextField
              label="Search employees"
              value={searchInput}
              onChange={(event) => setSearchInput(event.target.value)}
              size="small"
              fullWidth
            />
            <FormControl size="small" className="status-filter">
              <InputLabel>Status</InputLabel>
              <Select
                label="Status"
                value={statusFilter}
                onChange={(event) => {
                  setPage(0)
                  setStatusFilter(event.target.value)
                }}
              >
                <MenuItem value="">All</MenuItem>
                <MenuItem value="active">Active</MenuItem>
                <MenuItem value="inactive">Inactive</MenuItem>
                <MenuItem value="on_leave">On leave</MenuItem>
              </Select>
            </FormControl>
            <Button type="submit" variant="outlined" startIcon={<SearchIcon />}>
              Search
            </Button>
          </Stack>
        </Stack>
      </Paper>

      {error && <Alert severity="error">{error}</Alert>}

      <Paper variant="outlined" className="table-panel">
        <Stack spacing={1}>
          <Typography variant="h6">{tableTitle}</Typography>
          {isLoading && <LinearProgress />}
          <TableContainer>
            <Table size="small">
              <TableHead>
                <TableRow>
                  <TableCell>Employee</TableCell>
                  <TableCell>Title</TableCell>
                  <TableCell>Email</TableCell>
                  <TableCell>Status</TableCell>
                  <TableCell align="right">Actions</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {employees.map((employee) => (
                  <TableRow key={employee.id} hover>
                    <TableCell>
                      <Typography fontWeight={700}>
                        {employee.first_name} {employee.last_name}
                      </Typography>
                      <Typography variant="caption" color="text.secondary">
                        {employee.employee_number}
                      </Typography>
                    </TableCell>
                    <TableCell>{employee.title}</TableCell>
                    <TableCell>{employee.email}</TableCell>
                    <TableCell>{employee.status.replace('_', ' ')}</TableCell>
                    <TableCell align="right">
                      {canManage ? (
                        <Stack direction="row" spacing={0.5} justifyContent="flex-end">
                          <IconButton aria-label="Edit employee" onClick={() => openEditDialog(employee)}>
                            <EditIcon fontSize="small" />
                          </IconButton>
                          <IconButton aria-label="Delete employee" onClick={() => setDeleteTarget(employee)}>
                            <DeleteIcon fontSize="small" />
                          </IconButton>
                        </Stack>
                      ) : (
                        <Typography variant="caption" color="text.secondary">
                          View only
                        </Typography>
                      )}
                    </TableCell>
                  </TableRow>
                ))}
                {!employees.length && !isLoading && (
                  <TableRow>
                    <TableCell colSpan={5}>
                      <Typography color="text.secondary">No employees found.</Typography>
                    </TableCell>
                  </TableRow>
                )}
              </TableBody>
            </Table>
          </TableContainer>
          <TablePagination
            component="div"
            count={total}
            page={page}
            rowsPerPage={pageSize}
            onPageChange={(_, nextPage) => setPage(nextPage)}
            onRowsPerPageChange={(event) => {
              setPage(0)
              setPageSize(Number(event.target.value))
            }}
            rowsPerPageOptions={[5, 10, 25]}
          />
        </Stack>
      </Paper>

      <Dialog open={dialogOpen} onClose={() => setDialogOpen(false)} fullWidth maxWidth="md">
        <Box component="form" onSubmit={handleSubmit}>
          <DialogTitle>{editingEmployee ? 'Edit employee' : 'Add employee'}</DialogTitle>
          <DialogContent>
            <Stack spacing={2} sx={{ pt: 1 }}>
              <Stack direction={{ xs: 'column', md: 'row' }} spacing={2}>
                <TextField label="Employee number" value={form.employee_number} onChange={(event) => updateForm('employee_number', event.target.value)} required fullWidth />
                <TextField label="Career level" value={form.career_level} onChange={(event) => updateForm('career_level', event.target.value)} fullWidth />
              </Stack>
              <Stack direction={{ xs: 'column', md: 'row' }} spacing={2}>
                <TextField label="First name" value={form.first_name} onChange={(event) => updateForm('first_name', event.target.value)} required fullWidth />
                <TextField label="Last name" value={form.last_name} onChange={(event) => updateForm('last_name', event.target.value)} required fullWidth />
              </Stack>
              <Stack direction={{ xs: 'column', md: 'row' }} spacing={2}>
                <TextField label="Email" type="email" value={form.email} onChange={(event) => updateForm('email', event.target.value)} required fullWidth />
                <TextField label="Title" value={form.title} onChange={(event) => updateForm('title', event.target.value)} required fullWidth />
              </Stack>
              <Stack direction={{ xs: 'column', md: 'row' }} spacing={2}>
                <TextField label="Department ID" type="number" value={form.department_id} onChange={(event) => updateForm('department_id', event.target.value)} fullWidth />
                <TextField label="Manager ID" type="number" value={form.manager_id} onChange={(event) => updateForm('manager_id', event.target.value)} fullWidth />
              </Stack>
              <Stack direction={{ xs: 'column', md: 'row' }} spacing={2}>
                <TextField label="Hire date" type="date" value={form.hire_date} onChange={(event) => updateForm('hire_date', event.target.value)} InputLabelProps={{ shrink: true }} fullWidth />
                <FormControl fullWidth>
                  <InputLabel>Status</InputLabel>
                  <Select label="Status" value={form.status} onChange={(event) => updateForm('status', event.target.value)}>
                    <MenuItem value="active">Active</MenuItem>
                    <MenuItem value="inactive">Inactive</MenuItem>
                    <MenuItem value="on_leave">On leave</MenuItem>
                  </Select>
                </FormControl>
              </Stack>
            </Stack>
          </DialogContent>
          <DialogActions>
            <Button onClick={() => setDialogOpen(false)}>Cancel</Button>
            <Button type="submit" variant="contained">
              {editingEmployee ? 'Save changes' : 'Create employee'}
            </Button>
          </DialogActions>
        </Box>
      </Dialog>

      <Dialog open={Boolean(deleteTarget)} onClose={() => setDeleteTarget(null)}>
        <DialogTitle>Delete employee?</DialogTitle>
        <DialogContent>
          <Typography>
            This removes {deleteTarget?.first_name} {deleteTarget?.last_name} from the employee directory.
          </Typography>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setDeleteTarget(null)}>Cancel</Button>
          <Button color="error" variant="contained" onClick={handleDeleteConfirmed}>
            Delete
          </Button>
        </DialogActions>
      </Dialog>
    </Stack>
  )
}

export default EmployeesPage
