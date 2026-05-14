import { useRef, useState } from 'react'
import {
  Alert,
  Box,
  Button,
  Card,
  CardActions,
  CardContent,
  Grid,
  Paper,
  Stack,
  TextField,
  Typography,
} from '@mui/material'
import LoginIcon from '@mui/icons-material/Login'
import AdminPanelSettingsIcon from '@mui/icons-material/AdminPanelSettings'
import SupervisorAccountIcon from '@mui/icons-material/SupervisorAccount'
import PersonIcon from '@mui/icons-material/Person'
import { login } from '../services/api'

const demoRoles = [
  {
    title: 'HR Admin',
    description: 'Full organization access',
    email: 'swasti.arya@acme.test',
    password: 'admin123',
    icon: <AdminPanelSettingsIcon />,
  },
  {
    title: 'Manager',
    description: 'Team management access',
    email: 'asha.raman@acme.test',
    password: 'manager123',
    icon: <SupervisorAccountIcon />,
  },
  {
    title: 'Employee',
    description: 'Self-service access',
    email: 'rahul.sharma@acme.test',
    password: 'employee123',
    icon: <PersonIcon />,
  },
]

function normalizeEmail(value) {
  return value.trim().toLowerCase()
}

function LoginPage({ onAuthenticated }) {
  const [email, setEmail] = useState('swasti.arya@acme.test')
  const [password, setPassword] = useState('admin123')
  const [error, setError] = useState('')
  const [isSubmitting, setIsSubmitting] = useState(false)
  const authInFlightRef = useRef(false)

  async function handleSubmit(event) {
    event.preventDefault()
    if (authInFlightRef.current) return

    const loginEmail = normalizeEmail(email)

    setError('')
    setIsSubmitting(true)
    authInFlightRef.current = true

    try {
      const session = await login(loginEmail, password)
      setEmail(loginEmail)
      onAuthenticated(session)
    } catch (err) {
      setError(err.message)
    } finally {
      authInFlightRef.current = false
      setIsSubmitting(false)
    }
  }

  async function quickLogin(demoEmail, demoPassword) {
    if (authInFlightRef.current) return

    const loginEmail = normalizeEmail(demoEmail)

    setEmail(loginEmail)
    setPassword(demoPassword)
    setError('')
    setIsSubmitting(true)
    authInFlightRef.current = true

    try {
      const session = await login(loginEmail, demoPassword)
      onAuthenticated(session)
    } catch (err) {
      setError(err.message)
    } finally {
      authInFlightRef.current = false
      setIsSubmitting(false)
    }
  }

  function handleRoleButtonClick(event, role) {
    event.stopPropagation()
    quickLogin(role.email, role.password)
  }

  return (
    <Box className="login-wrap">
      <Paper className="login-panel" variant="outlined">
        <Stack spacing={3} className="login-content">
          <Stack spacing={1.5} alignItems="center" textAlign="center">
            <Box component="img" src="/citi-logo.png" alt="Citi" className="login-logo" />
            <Typography variant="overline" color="secondary">
              Enterprise performance banking
            </Typography>
            <Typography variant="h4" component="h2">
              Welcome to Performance Center
            </Typography>
            <Typography color="text.secondary">
              A secure workspace for talent reviews, skill intelligence, and development progress.
            </Typography>
          </Stack>

          {error && <Alert severity="error">{error}</Alert>}

          <Stack component="form" spacing={2} onSubmit={handleSubmit} className="login-form">
            <TextField
              label="Email"
              type="email"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              fullWidth
              required
            />
            <TextField
              label="Password"
              type="password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              fullWidth
              required
            />
            <Button
              type="submit"
              variant="contained"
              size="large"
              startIcon={<LoginIcon />}
              disabled={isSubmitting}
            >
              {isSubmitting ? 'Signing in' : 'Sign in'}
            </Button>
          </Stack>

          <Box>
            <Typography variant="h6" gutterBottom>
              Quick Demo Login
            </Typography>
            <Grid container spacing={2} alignItems="stretch">
              {demoRoles.map((role) => (
                <Grid item xs={12} sm={4} key={role.title}>
                  <Card
                    className="role-login-card"
                    aria-disabled={isSubmitting}
                    onClick={() => quickLogin(role.email, role.password)}
                    role="button"
                    tabIndex={0}
                    onKeyDown={(event) => {
                      if (event.key === 'Enter' || event.key === ' ') {
                        event.preventDefault()
                        quickLogin(role.email, role.password)
                      }
                    }}
                  >
                    <CardContent>
                      <Stack spacing={1.25} alignItems="center">
                        <Box className="role-login-icon">{role.icon}</Box>
                        <Typography variant="h6">{role.title}</Typography>
                        <Typography variant="body2" color="text.secondary" textAlign="center">
                          {role.description}
                        </Typography>
                      </Stack>
                    </CardContent>
                    <CardActions>
                      <Button
                        type="button"
                        variant="outlined"
                        size="small"
                        disabled={isSubmitting}
                        startIcon={<LoginIcon />}
                        fullWidth
                        onClick={(event) => handleRoleButtonClick(event, role)}
                      >
                        Sign in
                      </Button>
                    </CardActions>
                  </Card>
                </Grid>
              ))}
            </Grid>
          </Box>

          <Alert severity="info" variant="outlined" className="demo-account-note">
            Demo accounts: swasti.arya@acme.test / admin123, asha.raman@acme.test / manager123, rahul.sharma@acme.test / employee123
          </Alert>
        </Stack>
      </Paper>
    </Box>
  )
}

export default LoginPage
