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
  Rating,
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
import FilterAltIcon from '@mui/icons-material/FilterAlt'
import {
  createPerformanceReview,
  deletePerformanceReview,
  getEmployees,
  getPerformanceReviews,
  updatePerformanceReview,
} from '../services/api'

const emptyForm = {
  employee_id: '',
  reviewer_id: '',
  review_period: '',
  rating: 3,
  strengths: '',
  improvement_areas: '',
  status: 'draft',
  reviewed_at: '',
}

function normalizeReviewPayload(form) {
  return {
    employee_id: Number(form.employee_id),
    reviewer_id: form.reviewer_id ? Number(form.reviewer_id) : null,
    review_period: form.review_period,
    rating: Number(form.rating),
    strengths: form.strengths || null,
    improvement_areas: form.improvement_areas || null,
    status: form.status,
    reviewed_at: form.reviewed_at || null,
  }
}

function employeeLabel(employee) {
  if (!employee) return 'Unknown employee'
  return `${employee.first_name} ${employee.last_name}`
}

function PerformanceReviewsPage({ session, onBack, onNotify }) {
  const canManage = ['manager', 'hr_admin'].includes(session.user.role)
  const [reviews, setReviews] = useState([])
  const [employees, setEmployees] = useState([])
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(0)
  const [pageSize, setPageSize] = useState(10)
  const [employeeFilter, setEmployeeFilter] = useState('')
  const [reviewerFilter, setReviewerFilter] = useState('')
  const [ratingFilter, setRatingFilter] = useState('')
  const [periodFilter, setPeriodFilter] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState('')
  const [dialogOpen, setDialogOpen] = useState(false)
  const [editingReview, setEditingReview] = useState(null)
  const [form, setForm] = useState(emptyForm)
  const [deleteTarget, setDeleteTarget] = useState(null)

  const employeesById = useMemo(
    () => new Map(employees.map((employee) => [employee.id, employee])),
    [employees],
  )

  const loadEmployees = useCallback(async () => {
    try {
      const response = await getEmployees(session.access_token, { page_size: 100 })
      setEmployees(response.items)
    } catch (err) {
      setError(err.message)
    }
  }, [session.access_token])

  const loadReviews = useCallback(async (nextPage = page) => {
    setIsLoading(true)
    setError('')

    try {
      const response = await getPerformanceReviews(session.access_token, {
        page: nextPage + 1,
        page_size: pageSize,
        employee_id: employeeFilter,
        reviewer_id: reviewerFilter,
        rating: ratingFilter,
        review_period: periodFilter,
      })
      setReviews(response.items)
      setTotal(response.total)
    } catch (err) {
      setError(err.message)
    } finally {
      setIsLoading(false)
    }
  }, [employeeFilter, page, pageSize, periodFilter, ratingFilter, reviewerFilter, session.access_token])

  useEffect(() => {
    // Fetching lookup data on page entry keeps the form options in sync with the API.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    loadEmployees()
  }, [loadEmployees])

  useEffect(() => {
    // Fetching server data after pagination/filter changes is the intended page synchronization point.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    loadReviews()
  }, [loadReviews])

  function applyFilters(event) {
    event.preventDefault()
    setPage(0)
    loadReviews(0)
  }

  function openCreateDialog() {
    setEditingReview(null)
    setForm({
      ...emptyForm,
      reviewer_id: session.user.employee_id || '',
    })
    setDialogOpen(true)
  }

  function openEditDialog(review) {
    setEditingReview(review)
    setForm({
      employee_id: review.employee_id,
      reviewer_id: review.reviewer_id || '',
      review_period: review.review_period,
      rating: Number(review.rating),
      strengths: review.strengths || '',
      improvement_areas: review.improvement_areas || '',
      status: review.status,
      reviewed_at: review.reviewed_at || '',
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
      const payload = normalizeReviewPayload(form)
      if (editingReview) {
        await updatePerformanceReview(session.access_token, editingReview.id, payload)
        onNotify?.('Performance review updated')
      } else {
        await createPerformanceReview(session.access_token, payload)
        onNotify?.('Performance review created')
      }
      setDialogOpen(false)
      await loadReviews()
    } catch (err) {
      setError(err.message)
    }
  }

  async function handleDeleteConfirmed() {
    if (!deleteTarget) return
    setError('')

    try {
      await deletePerformanceReview(session.access_token, deleteTarget.id)
      setDeleteTarget(null)
      onNotify?.('Performance review deleted')
      await loadReviews()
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
                Performance Reviews
              </Typography>
              <Typography color="text.secondary">
                Track ratings, review history, strengths, and development feedback.
              </Typography>
            </Box>
            {canManage && (
              <Button variant="contained" startIcon={<AddIcon />} onClick={openCreateDialog}>
                Add review
              </Button>
            )}
          </Stack>

          <Stack component="form" onSubmit={applyFilters} direction={{ xs: 'column', md: 'row' }} spacing={2}>
            <FormControl size="small" className="status-filter">
              <InputLabel>Employee</InputLabel>
              <Select label="Employee" value={employeeFilter} onChange={(event) => setEmployeeFilter(event.target.value)}>
                <MenuItem value="">All</MenuItem>
                {employees.map((employee) => (
                  <MenuItem value={employee.id} key={employee.id}>{employeeLabel(employee)}</MenuItem>
                ))}
              </Select>
            </FormControl>
            <FormControl size="small" className="status-filter">
              <InputLabel>Reviewer</InputLabel>
              <Select label="Reviewer" value={reviewerFilter} onChange={(event) => setReviewerFilter(event.target.value)}>
                <MenuItem value="">All</MenuItem>
                {employees.map((employee) => (
                  <MenuItem value={employee.id} key={employee.id}>{employeeLabel(employee)}</MenuItem>
                ))}
              </Select>
            </FormControl>
            <FormControl size="small" className="status-filter">
              <InputLabel>Rating</InputLabel>
              <Select label="Rating" value={ratingFilter} onChange={(event) => setRatingFilter(event.target.value)}>
                <MenuItem value="">All</MenuItem>
                {[1, 2, 3, 4, 5].map((rating) => (
                  <MenuItem value={rating} key={rating}>{rating}</MenuItem>
                ))}
              </Select>
            </FormControl>
            <TextField
              label="Review period"
              value={periodFilter}
              onChange={(event) => setPeriodFilter(event.target.value)}
              size="small"
            />
            <Button type="submit" variant="outlined" startIcon={<FilterAltIcon />}>
              Apply
            </Button>
          </Stack>
        </Stack>
      </Paper>

      {error && <Alert severity="error">{error}</Alert>}

      <Paper variant="outlined" className="table-panel">
        <Stack spacing={1}>
          <Typography variant="h6">{total === 1 ? '1 review' : `${total} reviews`}</Typography>
          {isLoading && <LinearProgress />}
          <TableContainer>
            <Table size="small">
              <TableHead>
                <TableRow>
                  <TableCell>Employee</TableCell>
                  <TableCell>Reviewer</TableCell>
                  <TableCell>Period</TableCell>
                  <TableCell>Rating</TableCell>
                  <TableCell>Status</TableCell>
                  <TableCell align="right">Actions</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {reviews.map((review) => (
                  <TableRow key={review.id} hover>
                    <TableCell>{employeeLabel(employeesById.get(review.employee_id))}</TableCell>
                    <TableCell>{employeeLabel(employeesById.get(review.reviewer_id))}</TableCell>
                    <TableCell>{review.review_period}</TableCell>
                    <TableCell><Rating value={Number(review.rating)} readOnly size="small" /></TableCell>
                    <TableCell>{review.status}</TableCell>
                    <TableCell align="right">
                      {canManage ? (
                        <Stack direction="row" spacing={0.5} justifyContent="flex-end">
                          <IconButton aria-label="Edit review" onClick={() => openEditDialog(review)}>
                            <EditIcon fontSize="small" />
                          </IconButton>
                          <IconButton aria-label="Delete review" onClick={() => setDeleteTarget(review)}>
                            <DeleteIcon fontSize="small" />
                          </IconButton>
                        </Stack>
                      ) : (
                        <Typography variant="caption" color="text.secondary">View only</Typography>
                      )}
                    </TableCell>
                  </TableRow>
                ))}
                {!reviews.length && !isLoading && (
                  <TableRow>
                    <TableCell colSpan={6}>
                      <Typography color="text.secondary">No performance reviews found.</Typography>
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
            onPageChange={(_, nextPage) => {
              setPage(nextPage)
            }}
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
          <DialogTitle>{editingReview ? 'Edit review' : 'Add review'}</DialogTitle>
          <DialogContent>
            <Stack spacing={2} sx={{ pt: 1 }}>
              <Stack direction={{ xs: 'column', md: 'row' }} spacing={2}>
                <FormControl fullWidth required>
                  <InputLabel>Employee</InputLabel>
                  <Select label="Employee" value={form.employee_id} onChange={(event) => updateForm('employee_id', event.target.value)}>
                    {employees.map((employee) => (
                      <MenuItem value={employee.id} key={employee.id}>{employeeLabel(employee)}</MenuItem>
                    ))}
                  </Select>
                </FormControl>
                <FormControl fullWidth>
                  <InputLabel>Reviewer</InputLabel>
                  <Select label="Reviewer" value={form.reviewer_id} onChange={(event) => updateForm('reviewer_id', event.target.value)}>
                    <MenuItem value="">Use current user</MenuItem>
                    {employees.map((employee) => (
                      <MenuItem value={employee.id} key={employee.id}>{employeeLabel(employee)}</MenuItem>
                    ))}
                  </Select>
                </FormControl>
              </Stack>
              <Stack direction={{ xs: 'column', md: 'row' }} spacing={2}>
                <TextField label="Review period" value={form.review_period} onChange={(event) => updateForm('review_period', event.target.value)} required fullWidth />
                <TextField label="Reviewed date" type="date" value={form.reviewed_at} onChange={(event) => updateForm('reviewed_at', event.target.value)} InputLabelProps={{ shrink: true }} fullWidth />
              </Stack>
              <Stack direction={{ xs: 'column', md: 'row' }} spacing={2} alignItems={{ md: 'center' }}>
                <Box className="rating-field">
                  <Typography variant="body2" color="text.secondary">Rating</Typography>
                  <Rating value={Number(form.rating)} onChange={(_, value) => updateForm('rating', value || 1)} />
                </Box>
                <FormControl fullWidth>
                  <InputLabel>Status</InputLabel>
                  <Select label="Status" value={form.status} onChange={(event) => updateForm('status', event.target.value)}>
                    <MenuItem value="draft">Draft</MenuItem>
                    <MenuItem value="submitted">Submitted</MenuItem>
                    <MenuItem value="final">Final</MenuItem>
                  </Select>
                </FormControl>
              </Stack>
              <TextField label="Strengths" value={form.strengths} onChange={(event) => updateForm('strengths', event.target.value)} multiline minRows={3} fullWidth />
              <TextField label="Improvement areas" value={form.improvement_areas} onChange={(event) => updateForm('improvement_areas', event.target.value)} multiline minRows={3} fullWidth />
            </Stack>
          </DialogContent>
          <DialogActions>
            <Button onClick={() => setDialogOpen(false)}>Cancel</Button>
            <Button type="submit" variant="contained">
              {editingReview ? 'Save changes' : 'Create review'}
            </Button>
          </DialogActions>
        </Box>
      </Dialog>

      <Dialog open={Boolean(deleteTarget)} onClose={() => setDeleteTarget(null)}>
        <DialogTitle>Delete review?</DialogTitle>
        <DialogContent>
          <Typography>This removes the selected performance review from history.</Typography>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setDeleteTarget(null)}>Cancel</Button>
          <Button color="error" variant="contained" onClick={handleDeleteConfirmed}>Delete</Button>
        </DialogActions>
      </Dialog>
    </Stack>
  )
}

export default PerformanceReviewsPage
