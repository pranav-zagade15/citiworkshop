import {
  Avatar,
  AppBar,
  Box,
  Button,
  Chip,
  Container,
  Divider,
  IconButton,
  Paper,
  Stack,
  Tooltip,
  Toolbar,
  Typography,
} from '@mui/material'
import AssignmentTurnedInIcon from '@mui/icons-material/AssignmentTurnedIn'
import BusinessCenterIcon from '@mui/icons-material/BusinessCenter'
import DashboardIcon from '@mui/icons-material/Dashboard'
import MenuBookIcon from '@mui/icons-material/MenuBook'
import LogoutIcon from '@mui/icons-material/Logout'
import PeopleIcon from '@mui/icons-material/People'
import PsychologyIcon from '@mui/icons-material/Psychology'
import SchoolIcon from '@mui/icons-material/School'
import { useMediaQuery } from 'react-responsive'

const navItems = [
  { id: 'dashboard', label: 'Dashboard', icon: <DashboardIcon /> },
  { id: 'employees', label: 'Employees', icon: <PeopleIcon /> },
  { id: 'performance-reviews', label: 'Reviews', icon: <AssignmentTurnedInIcon /> },
  { id: 'projects', label: 'Projects', icon: <BusinessCenterIcon /> },
  { id: 'skills', label: 'Skills', icon: <PsychologyIcon /> },
  { id: 'training-development', label: 'Development', icon: <SchoolIcon /> },
]

function AppLayout({ children, user, activeView, onNavigate, onLogout }) {
  const isMobile = useMediaQuery({ maxWidth: 767 })
  const userInitials = user?.name
    ?.split(' ')
    .map((part) => part[0])
    .join('')
    .slice(0, 2)
    .toUpperCase()

  return (
    <Box className="app-shell">
      <AppBar position="sticky" elevation={0} color="inherit" className="topbar">
        <Toolbar className="toolbar">
          <Stack direction="row" spacing={1.5} alignItems="center" className="brand-lockup">
            <Box component="img" src="/citi-logo.png" alt="Citi" className="brand-logo" />
            <Box>
              <Typography variant={isMobile ? 'subtitle1' : 'h6'} component="h1">
                Performance Center
              </Typography>
              {!isMobile && (
                <Typography variant="caption" color="text.secondary">
                  Trusted insights for growth and economic progress
                </Typography>
              )}
            </Box>
          </Stack>

          {user && (
            <Stack direction="row" spacing={1} alignItems="center">
              {!isMobile && (
                <Stack spacing={0} alignItems="flex-end">
                  <Typography variant="body2" fontWeight={700}>
                    {user.name}
                  </Typography>
                  <Typography variant="caption" color="text.secondary">
                    {user.title || user.email}
                  </Typography>
                </Stack>
              )}
              <Chip label={user.role.replace('_', ' ')} size="small" className="role-chip" />
              <Avatar className="user-avatar">{userInitials}</Avatar>
              <Tooltip title="Sign out">
                <IconButton onClick={onLogout} size="small" aria-label="Sign out">
                  <LogoutIcon fontSize="small" />
                </IconButton>
              </Tooltip>
            </Stack>
          )}
        </Toolbar>
      </AppBar>

      {user ? (
        <Box className="workspace-shell">
          <Paper className="side-nav" variant="outlined">
            <Stack spacing={2}>
              <Box>
                <Typography variant="overline" color="text.secondary">
                  Citi Workspace
                </Typography>
                <Typography variant="h6">Talent Performance</Typography>
              </Box>
              <Divider />
              <Stack spacing={0.5}>
                {navItems.map((item) => (
                  <Button
                    key={item.id}
                    className={`nav-button ${activeView === item.id ? 'active' : ''}`}
                    startIcon={item.icon}
                    onClick={() => onNavigate(item.id)}
                    fullWidth
                  >
                    {item.label}
                  </Button>
                ))}
              </Stack>
              <Box className="side-nav-footer">
                <MenuBookIcon fontSize="small" color="primary" />
                <Typography variant="body2" color="text.secondary">
                  Review performance, skills, learning, and growth with enterprise clarity.
                </Typography>
              </Box>
            </Stack>
          </Paper>

          <Box className="workspace-main">
            {isMobile && (
              <Paper className="mobile-nav" variant="outlined">
                <Stack direction="row" spacing={1}>
                  {navItems.map((item) => (
                    <Button
                      key={item.id}
                      size="small"
                      startIcon={item.icon}
                      className={activeView === item.id ? 'active' : ''}
                      onClick={() => onNavigate(item.id)}
                    >
                      {item.label}
                    </Button>
                  ))}
                </Stack>
              </Paper>
            )}
            <Container maxWidth="xl" className="page-container">
              {children}
            </Container>
          </Box>
        </Box>
      ) : (
        <Container maxWidth="xl" className="page-container">
          {children}
        </Container>
      )}
    </Box>
  )
}

export default AppLayout
