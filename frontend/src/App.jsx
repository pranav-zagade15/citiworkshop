import { useMemo, useState } from 'react'
import { Alert, CssBaseline, Snackbar, ThemeProvider, createTheme } from '@mui/material'
import './App.css'
import AppLayout from './components/AppLayout'
import DashboardPage from './pages/DashboardPage'
import EmployeesPage from './pages/EmployeesPage'
import LoginPage from './pages/LoginPage'
import PerformanceReviewsPage from './pages/PerformanceReviewsPage'
import ProjectsPage from './pages/ProjectsPage'
import SkillsPage from './pages/SkillsPage'
import TrainingDevelopmentPage from './pages/TrainingDevelopmentPage'

function App() {
  const [session, setSession] = useState(() => {
    const stored = window.localStorage.getItem('performance-session')
    return stored ? JSON.parse(stored) : null
  })
  const [activeView, setActiveView] = useState('dashboard')
  const [toast, setToast] = useState({ open: false, message: '', severity: 'success' })

  const theme = useMemo(
    () =>
      createTheme({
        palette: {
          mode: 'light',
          primary: { main: '#255be3', dark: '#063b9e', light: '#dce7ff' },
          secondary: { main: '#d71920', dark: '#9f1017', light: '#ffe3e5' },
          success: { main: '#247a4d' },
          warning: { main: '#b56b00' },
          error: { main: '#b42318' },
          background: { default: '#f4f7fb', paper: '#ffffff' },
          text: { primary: '#101828', secondary: '#526174' },
          divider: '#d9e2ef',
        },
        shape: { borderRadius: 10 },
        typography: {
          fontFamily: ['Inter', 'system-ui', 'Arial', 'sans-serif'].join(','),
          h4: { fontWeight: 780, letterSpacing: 0 },
          h5: { fontWeight: 760, letterSpacing: 0 },
          h6: { fontWeight: 740, letterSpacing: 0 },
          button: { fontWeight: 700, textTransform: 'none', letterSpacing: 0 },
          overline: { fontWeight: 800, letterSpacing: 0.8 },
        },
        components: {
          MuiPaper: {
            styleOverrides: {
              root: {
                backgroundImage: 'none',
              },
            },
          },
          MuiButton: {
            defaultProps: {
              disableElevation: true,
            },
            styleOverrides: {
              root: {
                borderRadius: 8,
                minHeight: 38,
                transition: 'background-color 160ms ease, border-color 160ms ease, box-shadow 160ms ease, transform 160ms ease',
              },
              containedPrimary: {
                backgroundImage: 'linear-gradient(135deg, #255be3 0%, #0b4fc4 100%)',
                boxShadow: '0 12px 22px rgba(37, 91, 227, 0.2)',
                '&:hover': {
                  boxShadow: '0 14px 28px rgba(37, 91, 227, 0.28)',
                  transform: 'translateY(-1px)',
                },
              },
              outlined: {
                borderColor: '#b8c8df',
              },
            },
          },
          MuiTextField: {
            defaultProps: {
              variant: 'outlined',
            },
          },
          MuiOutlinedInput: {
            styleOverrides: {
              root: {
                backgroundColor: '#ffffff',
                borderRadius: 8,
                transition: 'box-shadow 160ms ease, background-color 160ms ease',
                '&.Mui-focused': {
                  boxShadow: '0 0 0 4px rgba(37, 91, 227, 0.1)',
                },
              },
            },
          },
          MuiDialog: {
            defaultProps: {
              PaperProps: { className: 'dialog-panel' },
            },
          },
          MuiChip: {
            styleOverrides: {
              root: {
                borderRadius: 999,
                fontWeight: 700,
              },
            },
          },
          MuiTableCell: {
            styleOverrides: {
              head: {
                color: '#344054',
                fontSize: '0.76rem',
                fontWeight: 800,
                letterSpacing: 0.6,
                textTransform: 'uppercase',
                backgroundColor: '#f7f9fc',
              },
            },
          },
        },
      }),
    [],
  )

  function showToast(message, severity = 'success') {
    setToast({ open: true, message, severity })
  }

  function handleAuthenticated(nextSession) {
    window.localStorage.setItem('performance-session', JSON.stringify(nextSession))
    setSession(nextSession)
    setActiveView('dashboard')
    showToast('Signed in successfully')
  }

  function handleLogout() {
    window.localStorage.removeItem('performance-session')
    setSession(null)
    setActiveView('dashboard')
    showToast('Signed out')
  }

  return (
    <ThemeProvider theme={theme}>
      <CssBaseline />
      <AppLayout
        user={session?.user}
        activeView={activeView}
        onNavigate={setActiveView}
        onLogout={handleLogout}
      >
        {!session && <LoginPage onAuthenticated={handleAuthenticated} />}
        {session && activeView === 'dashboard' && (
          <DashboardPage session={session} onNavigate={setActiveView} />
        )}
        {session && activeView === 'employees' && (
          <EmployeesPage session={session} onBack={() => setActiveView('dashboard')} onNotify={showToast} />
        )}
        {session && activeView === 'performance-reviews' && (
          <PerformanceReviewsPage session={session} onBack={() => setActiveView('dashboard')} onNotify={showToast} />
        )}
        {session && activeView === 'projects' && (
          <ProjectsPage session={session} onBack={() => setActiveView('dashboard')} />
        )}
        {session && activeView === 'skills' && (
          <SkillsPage session={session} onBack={() => setActiveView('dashboard')} onNotify={showToast} />
        )}
        {session && activeView === 'training-development' && (
          <TrainingDevelopmentPage session={session} onBack={() => setActiveView('dashboard')} onNotify={showToast} />
        )}
      </AppLayout>
      <Snackbar
        open={toast.open}
        autoHideDuration={3200}
        onClose={() => setToast((current) => ({ ...current, open: false }))}
        anchorOrigin={{ vertical: 'bottom', horizontal: 'right' }}
      >
        <Alert
          severity={toast.severity}
          variant="filled"
          onClose={() => setToast((current) => ({ ...current, open: false }))}
        >
          {toast.message}
        </Alert>
      </Snackbar>
    </ThemeProvider>
  )
}

export default App
