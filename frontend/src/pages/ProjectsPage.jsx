import { useCallback, useEffect, useMemo, useState } from 'react'
import {
  Alert,
  Box,
  Button,
  Chip,
  LinearProgress,
  Paper,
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
import ArrowBackIcon from '@mui/icons-material/ArrowBack'
import SearchIcon from '@mui/icons-material/Search'
import { getProjects } from '../services/api'

function ProjectsPage({ session, onBack }) {
  const [projects, setProjects] = useState([])
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(0)
  const [pageSize, setPageSize] = useState(10)
  const [searchInput, setSearchInput] = useState('')
  const [search, setSearch] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState('')

  const tableTitle = useMemo(() => (total === 1 ? '1 project' : `${total} projects`), [total])

  const loadProjects = useCallback(async () => {
    setIsLoading(true)
    setError('')
    try {
      const response = await getProjects(session.access_token, {
        page: page + 1,
        page_size: pageSize,
        search,
      })
      setProjects(response.items)
      setTotal(response.total)
    } catch (err) {
      setError(err.message)
    } finally {
      setIsLoading(false)
    }
  }, [page, pageSize, search, session.access_token])

  useEffect(() => {
    // Fetching server data after state changes is the intended page synchronization point.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    loadProjects()
  }, [loadProjects])

  function applySearch(event) {
    event.preventDefault()
    setPage(0)
    setSearch(searchInput)
  }

  return (
    <Stack spacing={3}>
      <Paper className="hero-panel" variant="outlined">
        <Stack spacing={2}>
          <Box>
            <Button startIcon={<ArrowBackIcon />} onClick={onBack} size="small">
              Dashboard
            </Button>
            <Typography variant="h4" component="h2">
              Projects
            </Typography>
            <Typography color="text.secondary">
              Team delivery outcomes connected to performance and development analytics.
            </Typography>
          </Box>
          <Stack component="form" onSubmit={applySearch} direction={{ xs: 'column', md: 'row' }} spacing={2}>
            <TextField
              label="Search projects"
              value={searchInput}
              onChange={(event) => setSearchInput(event.target.value)}
              size="small"
              fullWidth
            />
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
                  <TableCell>Project</TableCell>
                  <TableCell>Department</TableCell>
                  <TableCell>Manager</TableCell>
                  <TableCell>Status</TableCell>
                  <TableCell>Delivery</TableCell>
                  <TableCell>Completion</TableCell>
                  <TableCell>Project Score</TableCell>
                  <TableCell>Team Score</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {projects.map((project) => (
                  <TableRow key={project.id} hover>
                    <TableCell>
                      <Typography fontWeight={700}>{project.name}</Typography>
                      <Typography variant="caption" color="text.secondary">
                        {project.team_size} team members
                      </Typography>
                    </TableCell>
                    <TableCell>{project.department_name}</TableCell>
                    <TableCell>{project.manager_name || '-'}</TableCell>
                    <TableCell><Chip label={project.status} size="small" /></TableCell>
                    <TableCell><Chip label={project.delivery_status.replace('_', ' ')} size="small" color={project.delivery_status === 'delayed' || project.delivery_status === 'at_risk' ? 'warning' : 'success'} /></TableCell>
                    <TableCell>{project.completion_percentage}%</TableCell>
                    <TableCell>{project.project_performance_score}</TableCell>
                    <TableCell>{project.team_performance_score}</TableCell>
                  </TableRow>
                ))}
                {!projects.length && (
                  <TableRow>
                    <TableCell colSpan={8}>
                      <Box className="empty-state">
                        <Typography color="text.secondary">No project data available.</Typography>
                      </Box>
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
            onPageChange={(_event, nextPage) => setPage(nextPage)}
            rowsPerPage={pageSize}
            onRowsPerPageChange={(event) => {
              setPageSize(Number(event.target.value))
              setPage(0)
            }}
            rowsPerPageOptions={[5, 10, 25]}
          />
        </Stack>
      </Paper>
    </Stack>
  )
}

export default ProjectsPage
