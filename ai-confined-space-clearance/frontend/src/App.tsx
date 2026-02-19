import React from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { Provider } from 'react-redux';
import { ThemeProvider, createTheme, CssBaseline, Box, AppBar, Toolbar, Typography } from '@mui/material';
import EnhancedDashboard from './components/EnhancedDashboard';
import { store } from './store';

const theme = createTheme({
  palette: {
    mode: 'light',
    primary: {
      main: '#667eea',
      light: '#8b9cff',
      dark: '#4c5fbf',
    },
    secondary: {
      main: '#764ba2',
      light: '#a569d4',
      dark: '#543573',
    },
    success: {
      main: '#4CAF50',
      light: '#81c784',
      dark: '#388e3c',
    },
    warning: {
      main: '#FFC107',
      light: '#ffb74d',
      dark: '#ffa000',
    },
    error: {
      main: '#F44336',
      light: '#ef5350',
      dark: '#d32f2f',
    },
    background: {
      default: '#f5f7fa',
      paper: '#ffffff',
    },
  },
  typography: {
    fontFamily: '"Inter", "Roboto", "Helvetica", "Arial", sans-serif',
    h4: {
      fontWeight: 700,
      letterSpacing: '-0.5px',
    },
    h6: {
      fontWeight: 600,
      letterSpacing: '-0.3px',
    },
    body1: {
      letterSpacing: '0.2px',
    },
    body2: {
      letterSpacing: '0.15px',
    },
  },
  shape: {
    borderRadius: 12,
  },
  components: {
    MuiButton: {
      styleOverrides: {
        root: {
          textTransform: 'none',
          fontWeight: 600,
          borderRadius: 8,
        },
      },
    },
    MuiCard: {
      styleOverrides: {
        root: {
          borderRadius: 12,
          border: '1px solid rgba(0,0,0,0.06)',
        },
      },
    },
  },
});

function App() {
  const locationId = 'site-001'; // Default location - can be made dynamic later

  return (
    <Provider store={store}>
      <ThemeProvider theme={theme}>
        <CssBaseline />
        <Router>
          <Box sx={{ display: 'flex', flexDirection: 'column', minHeight: '100vh' }}>
            {/* App Header */}
            <AppBar position="static" sx={{ background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)' }}>
              <Toolbar>
                <Typography variant="h6" component="div" sx={{ flexGrow: 1, fontWeight: 700 }}>
                  🛡️ Confined Space Entry Clearance System
                </Typography>
                <Typography variant="body2" sx={{ opacity: 0.8 }}>
                  Real-time Safety Monitoring
                </Typography>
              </Toolbar>
            </AppBar>

            {/* Main Content */}
            <Box sx={{ flex: 1, background: 'linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%)' }}>
              <Routes>
                <Route path="/" element={<EnhancedDashboard location_id={locationId} />} />
                <Route path="/dashboard" element={<EnhancedDashboard location_id={locationId} />} />
                <Route path="*" element={<Navigate to="/" replace />} />
              </Routes>
            </Box>

            {/* Footer */}
            <Box sx={{ bgcolor: '#f5f5f5', py: 2, textAlign: 'center', borderTop: '1px solid #ddd' }}>
              <Typography variant="body2" color="textSecondary">
                © 2026 AI-Based Confined Space Safety System | Version 1.0.0
              </Typography>
            </Box>
          </Box>
        </Router>
      </ThemeProvider>
    </Provider>
  );
}

export default App;
