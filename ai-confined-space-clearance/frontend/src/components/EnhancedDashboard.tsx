import React, { useEffect, useState } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import {
  Box,
  Container,
  Grid,
  Paper,
  Typography,
  Card,
  CardContent,
  Chip,
  Alert,
  CircularProgress,
  Divider,
  LinearProgress,
  Button,
  Icon,
  Tooltip,
  keyframes,
} from '@mui/material';
import { styled } from '@mui/material/styles';
import ErrorOutlineIcon from '@mui/icons-material/ErrorOutline';
import CheckCircleIcon from '@mui/icons-material/CheckCircle';
import WarningIcon from '@mui/icons-material/Warning';
import RefreshIcon from '@mui/icons-material/Refresh';
import io from 'socket.io-client';

import {
  setLatestAssessment,
  setHistoricalData,
  setEmergencyEvents,
  addNotification,
  setLoading,
  setError,
} from '../store/riskSlice';
import { RootState, AppDispatch } from '../store';
import { apiService } from '../services/api';

interface LocationProps {
  location_id: string;
}

// Mock data for development/testing
const mockAssessment = {
  assessment_id: 'mock-001',
  location_id: 'site-001',
  timestamp: new Date().toISOString(),
  risk_level: 'MEDIUM',
  risk_score: 45,
  hazards: [],
  recommendations: [
    'Ensure proper ventilation systems are active',
    'Check all gas sensors daily',
    'Monitor water level continuously'
  ],
  confidence: 0.925,
  overall_confidence: 0.925,
  sensor_reading: {
    methane_ppm: 2500,
    hydrogen_sulfide_ppm: 45.2,
    oxygen_percent: 20.8,
    temperature_celsius: 22.5,
    humidity_percent: 65,
    water_level_cm: 12,
  },
};

// Animations
const pulse = keyframes`
  0%, 100% { opacity: 1; }
  50% { opacity: 0.7; }
`;

const slide = keyframes`
  from { transform: translateX(-10px); opacity: 0; }
  to { transform: translateX(0); opacity: 1; }
`;

const glow = keyframes`
  0%, 100% { box-shadow: 0 0 20px rgba(76, 175, 80, 0.4); }
  50% { box-shadow: 0 0 30px rgba(76, 175, 80, 0.6); }
`;

// Styled Components
const DashboardContainer = styled(Container)(({ theme }) => ({
  paddingTop: theme.spacing(3),
  paddingBottom: theme.spacing(4),
  background: 'linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%)',
  minHeight: '100vh',
}));

const HeaderCard = styled(Paper)(({ theme }) => ({
  background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
  color: 'white',
  padding: theme.spacing(3),
  marginBottom: theme.spacing(3),
  borderRadius: theme.spacing(2),
  boxShadow: '0 20px 60px rgba(102, 126, 234, 0.3)',
  position: 'relative',
  overflow: 'hidden',
  '&::before': {
    content: '""',
    position: 'absolute',
    top: 0,
    right: 0,
    width: '200px',
    height: '200px',
    background: 'radial-gradient(circle, rgba(255,255,255,0.1) 0%, transparent 70%)',
    borderRadius: '50%',
    pointerEvents: 'none',
  },
}));

const StatusCardPaper = styled(Card)(({ theme }) => ({
  height: '100%',
  borderRadius: theme.spacing(2),
  boxShadow: '0 10px 40px rgba(0,0,0,0.08)',
  transition: 'all 0.3s cubic-bezier(0.4, 0, 0.2, 1)',
  border: '1px solid rgba(255,255,255,0.5)',
  background: 'rgba(255, 255, 255, 0.95)',
  backdropFilter: 'blur(10px)',
  '&:hover': {
    transform: 'translateY(-4px)',
    boxShadow: '0 20px 50px rgba(0,0,0,0.12)',
  },
}));

const RiskGauge = styled(Box)(({ theme }) => ({
  position: 'relative',
  width: 180,
  height: 180,
  borderRadius: '50%',
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
  margin: '0 auto',
  background: 'radial-gradient(circle at 30% 30%, rgba(255,255,255,0.8), rgba(0,0,0,0.05))',
  boxShadow: '0 15px 50px rgba(0,0,0,0.1), inset 0 1px 0 rgba(255,255,255,0.5)',
  border: '2px solid rgba(102, 126, 234, 0.2)',
}));

const RiskScore = styled(Typography)(({ theme }) => ({
  fontSize: '3.5rem',
  fontWeight: 700,
  background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
  backgroundClip: 'text',
  WebkitBackgroundClip: 'text',
  WebkitTextFillColor: 'transparent',
}));

const MetricCard = styled(Card)(({ theme }) => ({
  height: '100%',
  borderRadius: theme.spacing(1.5),
  border: '1px solid rgba(0,0,0,0.08)',
  background: 'linear-gradient(135deg, rgba(255,255,255,0.95) 0%, rgba(248,249,250,0.95) 100%)',
  transition: 'all 0.3s ease',
  '&:hover': {
    boxShadow: '0 12px 35px rgba(0,0,0,0.1)',
    transform: 'translateY(-2px)',
  },
}));

const SensorCard = styled(Card)<{ status: 'safe' | 'warning' | 'critical' }>(
  ({ theme, status }) => {
    const statusColors = {
      safe: { bg: 'rgba(76, 175, 80, 0.05)', border: '#4CAF50', accent: 'rgba(76, 175, 80, 0.2)' },
      warning: { bg: 'rgba(255, 193, 7, 0.05)', border: '#FFC107', accent: 'rgba(255, 193, 7, 0.2)' },
      critical: { bg: 'rgba(244, 67, 54, 0.05)', border: '#F44336', accent: 'rgba(244, 67, 54, 0.2)' },
    };

    const colors = statusColors[status];
    return {
      height: '100%',
      borderRadius: theme.spacing(1.5),
      borderLeft: `4px solid ${colors.border}`,
      backgroundColor: colors.bg,
      boxShadow: `0 8px 24px ${colors.accent}`,
      transition: 'all 0.3s ease',
      background: `linear-gradient(135deg, ${colors.bg} 0%, rgba(255,255,255,0.95) 100%)`,
      '&:hover': {
        transform: 'translateY(-2px)',
        boxShadow: `0 12px 32px ${colors.accent}`,
      },
    };
  }
);

const ProgressBar = styled(LinearProgress)(({ theme }) => ({
  height: 8,
  borderRadius: 4,
  backgroundColor: 'rgba(0,0,0,0.08)',
  '& .MuiLinearProgress-bar': {
    borderRadius: 4,
    background: 'linear-gradient(90deg, #667eea 0%, #764ba2 100%)',
  },
}));

const StatusBadge = styled(Box)<{ status: 'safe' | 'warning' | 'critical' }>(
  ({ theme, status }) => {
    const statusConfig = {
      safe: { bg: '#4CAF50', icon: '✓' },
      warning: { bg: '#FFC107', icon: '⚠' },
      critical: { bg: '#F44336', icon: '✕' },
    };
    const config = statusConfig[status];
    return {
      display: 'inline-flex',
      alignItems: 'center',
      justifyContent: 'center',
      width: 36,
      height: 36,
      borderRadius: '50%',
      backgroundColor: config.bg,
      color: 'white',
      fontWeight: 700,
      fontSize: '1.2rem',
      boxShadow: `0 4px 15px ${config.bg}40`,
    };
  }
);

const ConnectionStatus = styled(Box, {
  shouldForwardProp: (prop) => prop !== 'connected',
})<{ connected: boolean }>(
  ({ theme, connected }) => ({
    display: 'flex',
    alignItems: 'center',
    gap: theme.spacing(1),
    padding: `${theme.spacing(1)} ${theme.spacing(2)}`,
    borderRadius: theme.spacing(1),
    backgroundColor: connected ? 'rgba(76, 175, 80, 0.1)' : 'rgba(244, 67, 54, 0.1)',
    border: `2px solid ${connected ? '#4CAF50' : '#F44336'}`,
    animation: connected ? 'none' : `${pulse} 2s ease-in-out infinite`,
    '& .MuiSvgIcon-root': {
      color: connected ? '#4CAF50' : '#F44336',
    },
  })
);

const EnhancedDashboard: React.FC<LocationProps> = ({ location_id }) => {
  const dispatch = useDispatch<AppDispatch>();
  const { latestAssessment, historicalData, emergencyEvents, loading, error } = useSelector(
    (state: RootState) => state.risk
  );

  const [socketConnected, setSocketConnected] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const [sensorStates, setSensorStates] = useState<Record<string, 'safe' | 'warning' | 'critical'>>({});

  // Fetch real data from API on component mount
  useEffect(() => {
    const fetchData = async () => {
      try {
        dispatch(setLoading(true));
        console.log('Fetching data for location:', location_id);

        // Fetch latest assessment
        const latestData = await apiService.getLatestAssessment(location_id);
        console.log('Latest assessment received:', latestData);

        // Transform API data to match Redux state format
        const transformedAssessment = {
          assessment_id: `assessment-${Date.now()}`,
          location_id: latestData.location_id,
          timestamp: latestData.sensor_reading.timestamp,
          risk_level: latestData.risk_assessment.risk_score <= 30 ? 'LOW' :
                     latestData.risk_assessment.risk_score <= 70 ? 'MEDIUM' : 'HIGH',
          risk_score: latestData.risk_assessment.risk_score,
          hazards: [],
          recommendations: [],
          confidence: latestData.risk_assessment.confidence,
          overall_confidence: latestData.risk_assessment.confidence,
          sensor_reading: latestData.sensor_reading,
        };

        dispatch(setLatestAssessment(transformedAssessment as any));
        updateSensorStates(transformedAssessment as any);

        // Fetch emergency events
        const emergencyData = await apiService.getEmergencyEvents(location_id);
        dispatch(setEmergencyEvents(emergencyData as any));

        dispatch(setLoading(false));
        console.log('Data fetching completed successfully');
      } catch (error) {
        console.error('Error fetching data:', error);
        dispatch(setError(error instanceof Error ? error.message : 'Failed to fetch data'));
        dispatch(setLoading(false));

        // Fallback to mock data on error
        dispatch(setLatestAssessment(mockAssessment as any));
        updateSensorStates(mockAssessment as any);
      }
    };

    fetchData();
  }, [dispatch, location_id]);

  // Initialize WebSocket connection
  useEffect(() => {
    const socket = io(import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000', {
      transports: ['websocket', 'polling'],
      reconnection: true,
      reconnectionDelay: 1000,
      reconnectionDelayMax: 5000,
      reconnectionAttempts: 5,
    });

    socket.on('connect', () => {
      setSocketConnected(true);
      socket.emit('subscribe_location', { location_id });
    });

    socket.on('risk_assessment_update', (data: any) => {
      dispatch(setLatestAssessment(data));
      updateSensorStates(data);
    });

    socket.on('disconnect', () => {
      setSocketConnected(false);
    });

    return () => {
      socket.disconnect();
    };
  }, [location_id, dispatch]);

  const updateSensorStates = (assessment: any) => {
    const states: Record<string, 'safe' | 'warning' | 'critical'> = {};

    if (assessment.sensor_reading) {
      const sr = assessment.sensor_reading;
      states.methane = sr.methane_ppm <= 5000 ? 'safe' : sr.methane_ppm <= 15000 ? 'warning' : 'critical';
      states.h2s = sr.hydrogen_sulfide_ppm <= 100 ? 'safe' : sr.hydrogen_sulfide_ppm <= 300 ? 'warning' : 'critical';
      states.oxygen = sr.oxygen_percent >= 19.5 && sr.oxygen_percent <= 23.5 ? 'safe' : 'warning';
      states.temp = sr.temperature_celsius >= -40 && sr.temperature_celsius <= 60 ? 'safe' : 'warning';
      states.humidity = sr.humidity_percent <= 95 ? 'safe' : 'warning';
      states.water = sr.water_level_cm <= 50 ? 'safe' : sr.water_level_cm <= 100 ? 'warning' : 'critical';
    }

    setSensorStates(states);
  };

  const handleRefresh = async () => {
    setRefreshing(true);
    try {
      const latestData = await apiService.getLatestAssessment(location_id);

      const transformedAssessment = {
        assessment_id: `assessment-${Date.now()}`,
        location_id: latestData.location_id,
        timestamp: latestData.sensor_reading.timestamp,
        risk_level: latestData.risk_assessment.risk_score <= 30 ? 'LOW' :
                   latestData.risk_assessment.risk_score <= 70 ? 'MEDIUM' : 'HIGH',
        risk_score: latestData.risk_assessment.risk_score,
        hazards: [],
        recommendations: [],
        confidence: latestData.risk_assessment.confidence,
        overall_confidence: latestData.risk_assessment.confidence,
        sensor_reading: latestData.sensor_reading,
      };

      dispatch(setLatestAssessment(transformedAssessment as any));
      updateSensorStates(transformedAssessment as any);
    } catch (error) {
      console.error('Error refreshing data:', error);
    } finally {
      setRefreshing(false);
    }
  };

  if (loading && !latestAssessment) {
    return (
      <DashboardContainer maxWidth="lg">
        <Box display="flex" justifyContent="center" alignItems="center" minHeight="600px">
          <CircularProgress size={60} />
        </Box>
      </DashboardContainer>
    );
  }
  
  const assessment = latestAssessment || mockAssessment;
  console.log('Rendering EnhancedDashboard with assessment:', assessment);

  const getRiskStatus = (): 'safe' | 'warning' | 'critical' => {
    const score = assessment.risk_score;
    if (score <= 30) return 'safe';
    if (score <= 70) return 'warning';
    return 'critical';
  };

  const getStatusLabel = (score: number) => {
    if (score <= 30) return '✓ CLEAR';
    if (score <= 70) return '⚠ CAUTION';
    return '✕ UNSAFE';
  };

  return (
    <DashboardContainer maxWidth="lg">
      {/* Header */}
      <HeaderCard elevation={0}>
        <Box display="flex" justifyContent="space-between" alignItems="center" position="relative" zIndex={1}>
          <Box>
            <Typography variant="h4" sx={{ fontWeight: 700, mb: 1 }}>
              🛡️ Confined Space Entry Clearance
            </Typography>
            <Typography variant="body2" sx={{ opacity: 0.9 }}>
              Real-time Safety Monitoring System • Location: {location_id}
            </Typography>
          </Box>
          <Box display="flex" gap={2} alignItems="center">
            <Tooltip title="Refresh data">
              <Button
                variant="contained"
                sx={{
                  backgroundColor: 'rgba(255,255,255,0.2)',
                  color: 'white',
                  '&:hover': { backgroundColor: 'rgba(255,255,255,0.3)' },
                  borderRadius: 2,
                }}
                onClick={handleRefresh}
                disabled={refreshing}
              >
                <RefreshIcon sx={{ animation: refreshing ? `${pulse} 1s infinite` : 'none' }} />
              </Button>
            </Tooltip>
            <ConnectionStatus connected={socketConnected}>
              {socketConnected ? <CheckCircleIcon /> : <ErrorOutlineIcon />}
              <Typography variant="body2" sx={{ fontWeight: 600 }}>
                {socketConnected ? 'Connected' : 'Offline'}
              </Typography>
            </ConnectionStatus>
          </Box>
        </Box>
      </HeaderCard>

      {/* Main Risk Display */}
      <Grid container spacing={3} sx={{ mb: 3 }}>
        {/* Risk Gauge */}
        <Grid item xs={12} md={5}>
          <StatusCardPaper>
            <CardContent>
              <Typography variant="h6" sx={{ mb: 3, fontWeight: 600 }}>
                Current Risk Assessment
              </Typography>
              {assessment && (
                <Box sx={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 2 }}>
                  <RiskGauge>
                    <RiskScore>{assessment.risk_score}</RiskScore>
                  </RiskGauge>
                  <Box sx={{ display: 'flex', alignItems: 'center', gap: 2, width: '100%' }}>
                    <StatusBadge status={getRiskStatus()} />
                    <Box sx={{ flex: 1 }}>
                      <Typography variant="h6" sx={{ fontWeight: 700 }}>
                        {getStatusLabel(assessment.risk_score)}
                      </Typography>
                      <Typography variant="body2" color="textSecondary">
                        Confidence: {(assessment.confidence * 100).toFixed(1)}%
                      </Typography>
                    </Box>
                  </Box>
                  <ProgressBar variant="determinate" value={assessment.risk_score} />
                  <Typography variant="caption" color="textSecondary" sx={{ textAlign: 'center' }}>
                    Last Update: {assessment.timestamp ? new Date(assessment.timestamp).toLocaleTimeString() : 'N/A'}
                  </Typography>
                </Box>
              )}
            </CardContent>
          </StatusCardPaper>
        </Grid>

        {/* Emergency Alerts */}
        <Grid item xs={12} md={7}>
          <StatusCardPaper>
            <CardContent>
              <Typography variant="h6" sx={{ mb: 2, fontWeight: 600 }}>
                🚨 Emergency Alerts
              </Typography>
              {emergencyEvents && emergencyEvents.length > 0 ? (
                <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1, maxHeight: 300, overflowY: 'auto' }}>
                  {emergencyEvents.slice(0, 5).map((event, idx) => (
                    <Alert
                      key={idx}
                      severity={event.severity === 'critical' ? 'error' : 'warning'}
                      sx={{
                        animation: `${slide} 0.3s ease-out`,
                        animationDelay: `${idx * 50}ms`,
                      }}
                    >
                      <Typography variant="body2" sx={{ fontWeight: 600 }}>
                        {event.event_type || 'Alert'}
                      </Typography>
                      <Typography variant="caption">{event.details}</Typography>
                    </Alert>
                  ))}
                </Box>
              ) : (
                <Alert severity="success">✓ No active alerts</Alert>
              )}
            </CardContent>
          </StatusCardPaper>
        </Grid>
      </Grid>

      {/* Sensor Data Section */}
      <Typography variant="h6" sx={{ mb: 2, fontWeight: 700 }}>
        📊 Environmental Sensors
      </Typography>

      <Grid container spacing={2} sx={{ mb: 3 }}>
        {assessment?.sensor_reading && (
          <>
            {/* Methane */}
            <Grid item xs={12} sm={6} md={4}>
              <SensorCard status={sensorStates.methane || 'safe'}>
                <CardContent>
                  <Box display="flex" justifyContent="space-between" alignItems="flex-start" mb={1}>
                    <Box>
                      <Typography variant="subtitle2" sx={{ opacity: 0.7 }}>
                        Methane (CH₄)
                      </Typography>
                      <Typography variant="h5" sx={{ fontWeight: 700, mt: 1 }}>
                        {assessment.sensor_reading.methane_ppm.toFixed(0)}
                        <Typography component="span" variant="body2" sx={{ opacity: 0.7 }}>
                          {' '}ppm
                        </Typography>
                      </Typography>
                    </Box>
                    <StatusBadge status={sensorStates.methane || 'safe'} />
                  </Box>
                  <ProgressBar
                    variant="determinate"
                    value={Math.min((assessment.sensor_reading.methane_ppm / 5000) * 100, 100)}
                  />
                  <Typography variant="caption" color="textSecondary">
                    Threshold: 5000 ppm
                  </Typography>
                </CardContent>
              </SensorCard>
            </Grid>

            {/* H2S */}
            <Grid item xs={12} sm={6} md={4}>
              <SensorCard status={sensorStates.h2s || 'safe'}>
                <CardContent>
                  <Box display="flex" justifyContent="space-between" alignItems="flex-start" mb={1}>
                    <Box>
                      <Typography variant="subtitle2" sx={{ opacity: 0.7 }}>
                        Hydrogen Sulfide (H₂S)
                      </Typography>
                      <Typography variant="h5" sx={{ fontWeight: 700, mt: 1 }}>
                        {assessment.sensor_reading.hydrogen_sulfide_ppm.toFixed(1)}
                        <Typography component="span" variant="body2" sx={{ opacity: 0.7 }}>
                          {' '}ppm
                        </Typography>
                      </Typography>
                    </Box>
                    <StatusBadge status={sensorStates.h2s || 'safe'} />
                  </Box>
                  <ProgressBar
                    variant="determinate"
                    value={Math.min((assessment.sensor_reading.hydrogen_sulfide_ppm / 100) * 100, 100)}
                  />
                  <Typography variant="caption" color="textSecondary">
                    Threshold: 100 ppm
                  </Typography>
                </CardContent>
              </SensorCard>
            </Grid>

            {/* Oxygen */}
            <Grid item xs={12} sm={6} md={4}>
              <SensorCard status={sensorStates.oxygen || 'safe'}>
                <CardContent>
                  <Box display="flex" justifyContent="space-between" alignItems="flex-start" mb={1}>
                    <Box>
                      <Typography variant="subtitle2" sx={{ opacity: 0.7 }}>
                        Oxygen (O₂)
                      </Typography>
                      <Typography variant="h5" sx={{ fontWeight: 700, mt: 1 }}>
                        {assessment.sensor_reading.oxygen_percent.toFixed(1)}
                        <Typography component="span" variant="body2" sx={{ opacity: 0.7 }}>
                          {' '}%
                        </Typography>
                      </Typography>
                    </Box>
                    <StatusBadge status={sensorStates.oxygen || 'safe'} />
                  </Box>
                  <ProgressBar variant="determinate" value={assessment.sensor_reading.oxygen_percent} />
                  <Typography variant="caption" color="textSecondary">
                    Safe Range: 19.5 - 23.5%
                  </Typography>
                </CardContent>
              </SensorCard>
            </Grid>

            {/* Temperature */}
            <Grid item xs={12} sm={6} md={4}>
              <SensorCard status={sensorStates.temp || 'safe'}>
                <CardContent>
                  <Box display="flex" justifyContent="space-between" alignItems="flex-start" mb={1}>
                    <Box>
                      <Typography variant="subtitle2" sx={{ opacity: 0.7 }}>
                        Temperature
                      </Typography>
                      <Typography variant="h5" sx={{ fontWeight: 700, mt: 1 }}>
                        {assessment.sensor_reading.temperature_celsius.toFixed(1)}
                        <Typography component="span" variant="body2" sx={{ opacity: 0.7 }}>
                          {' '}°C
                        </Typography>
                      </Typography>
                    </Box>
                    <StatusBadge status={sensorStates.temp || 'safe'} />
                  </Box>
                  <ProgressBar
                    variant="determinate"
                    value={Math.min(
                      ((assessment.sensor_reading.temperature_celsius + 40) / 100) * 100,
                      100
                    )}
                  />
                  <Typography variant="caption" color="textSecondary">
                    Range: -40 to 60°C
                  </Typography>
                </CardContent>
              </SensorCard>
            </Grid>

            {/* Humidity */}
            <Grid item xs={12} sm={6} md={4}>
              <SensorCard status={sensorStates.humidity || 'safe'}>
                <CardContent>
                  <Box display="flex" justifyContent="space-between" alignItems="flex-start" mb={1}>
                    <Box>
                      <Typography variant="subtitle2" sx={{ opacity: 0.7 }}>
                        Humidity
                      </Typography>
                      <Typography variant="h5" sx={{ fontWeight: 700, mt: 1 }}>
                        {assessment.sensor_reading.humidity_percent.toFixed(1)}
                        <Typography component="span" variant="body2" sx={{ opacity: 0.7 }}>
                          {' '}%
                        </Typography>
                      </Typography>
                    </Box>
                    <StatusBadge status={sensorStates.humidity || 'safe'} />
                  </Box>
                  <ProgressBar
                    variant="determinate"
                    value={assessment.sensor_reading.humidity_percent}
                  />
                  <Typography variant="caption" color="textSecondary">
                    Max: 95%
                  </Typography>
                </CardContent>
              </SensorCard>
            </Grid>

            {/* Water Level */}
            <Grid item xs={12} sm={6} md={4}>
              <SensorCard status={sensorStates.water || 'safe'}>
                <CardContent>
                  <Box display="flex" justifyContent="space-between" alignItems="flex-start" mb={1}>
                    <Box>
                      <Typography variant="subtitle2" sx={{ opacity: 0.7 }}>
                        Water Level
                      </Typography>
                      <Typography variant="h5" sx={{ fontWeight: 700, mt: 1 }}>
                        {assessment.sensor_reading.water_level_cm.toFixed(1)}
                        <Typography component="span" variant="body2" sx={{ opacity: 0.7 }}>
                          {' '}cm
                        </Typography>
                      </Typography>
                    </Box>
                    <StatusBadge status={sensorStates.water || 'safe'} />
                  </Box>
                  <ProgressBar
                    variant="determinate"
                    value={Math.min((assessment.sensor_reading.water_level_cm / 100) * 100, 100)}
                  />
                  <Typography variant="caption" color="textSecondary">
                    Alert: &gt; 100cm
                  </Typography>
                </CardContent>
              </SensorCard>
            </Grid>
          </>
        )}
      </Grid>

      {/* Summary Section */}
      <Grid container spacing={3}>
        <Grid item xs={12} md={6}>
          <MetricCard>
            <CardContent>
              <Typography variant="h6" sx={{ mb: 2, fontWeight: 600 }}>
                📋 Assessment Summary
              </Typography>
              {assessment && (
                <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1.5 }}>
                  <Box display="flex" justifyContent="space-between">
                    <Typography variant="body2" color="textSecondary">
                      Assessment ID:
                    </Typography>
                    <Typography variant="body2" sx={{ fontWeight: 600 }}>
                      {assessment.assessment_id}
                    </Typography>
                  </Box>
                  <Divider />
                  <Box display="flex" justifyContent="space-between">
                    <Typography variant="body2" color="textSecondary">
                      Risk Level:
                    </Typography>
                    <Chip
                      label={assessment.risk_level || 'MEDIUM'}
                      size="small"
                      color={
                        assessment.risk_level === 'LOW'
                          ? 'success'
                          : assessment.risk_level === 'CRITICAL'
                            ? 'error'
                            : 'warning'
                      }
                    />
                  </Box>
                  <Box display="flex" justifyContent="space-between">
                    <Typography variant="body2" color="textSecondary">
                      Confidence:
                    </Typography>
                    <Typography variant="body2" sx={{ fontWeight: 600 }}>
                      {(assessment.confidence * 100).toFixed(1)}%
                    </Typography>
                  </Box>
                </Box>
              )}
            </CardContent>
          </MetricCard>
        </Grid>

        <Grid item xs={12} md={6}>
          <MetricCard>
            <CardContent>
              <Typography variant="h6" sx={{ mb: 2, fontWeight: 600 }}>
                ✅ Recommendations
              </Typography>
              {assessment?.recommendations && assessment.recommendations.length > 0 ? (
                <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1 }}>
                  {assessment.recommendations.slice(0, 3).map((rec, idx) => (
                    <Box key={idx} display="flex" gap={1}>
                      <Typography sx={{ fontWeight: 700, color: '#667eea' }}>•</Typography>
                      <Typography variant="body2">{rec}</Typography>
                    </Box>
                  ))}
                </Box>
              ) : (
                <Typography variant="body2" color="textSecondary">
                  No specific recommendations at this time.
                </Typography>
              )}
            </CardContent>
          </MetricCard>
        </Grid>
      </Grid>
    </DashboardContainer>
  );
};

export default EnhancedDashboard;
