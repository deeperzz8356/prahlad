import React, { useEffect, useState } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { useNavigate } from 'react-router-dom';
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
} from '@mui/material';
import { styled } from '@mui/material/styles';
import ErrorOutlineIcon from '@mui/icons-material/ErrorOutline';
import CheckCircleIcon from '@mui/icons-material/CheckCircle';
import WarningIcon from '@mui/icons-material/Warning';
import io from 'socket.io-client';

import { RiskMeter } from './RiskMeter';
import { SensorDisplay } from './SensorDisplay';
import { AlertPanel } from './AlertPanel';
import { HistoricalChart } from './HistoricalChart';
import {
  setLatestAssessment,
  setHistoricalData,
  setEmergencyEvents,
  addNotification,
} from '../store/riskSlice';
import { RootState, AppDispatch } from '../store';

interface LocationProps {
  location_id: string;
}

const DashboardContainer = styled(Container)(({ theme }) => ({
  paddingTop: theme.spacing(3),
  paddingBottom: theme.spacing(3),
}));

const StatusCard = styled(Card)(({ theme }) => ({
  background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
  color: theme.palette.common.white,
  marginBottom: theme.spacing(2),
}));

const MetricGrid = styled(Grid)(({ theme }) => ({
  marginBottom: theme.spacing(2),
}));

const SensorGrid = styled(Grid)(({ theme }) => ({
  marginTop: theme.spacing(2),
}));

export const Dashboard: React.FC<LocationProps> = ({ location_id }) => {
  const dispatch = useDispatch<AppDispatch>();
  const navigate = useNavigate();
  const { latestAssessment, historicalData, emergencyEvents, loading, error } =
    useSelector((state: RootState) => state.risk);

  const [socketConnected, setSocketConnected] = useState(false);
  const [autoRefresh, setAutoRefresh] = useState(true);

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
      console.log('WebSocket connected');
      setSocketConnected(true);

      // Subscribe to location-specific updates
      socket.emit('subscribe_location', { location_id });
    });

    socket.on('risk_assessment_update', (data: any) => {
      console.log('Received risk assessment update:', data);
      dispatch(setLatestAssessment(data));
    });

    socket.on('sensor_data_update', (data: any) => {
      console.log('Received sensor data update:', data);
      // Update sensor data in state
    });

    socket.on('emergency_alert', (data: any) => {
      console.log('Emergency alert received:', data);
      dispatch(addNotification({
        type: 'error',
        message: `EMERGENCY: ${data.reason}`,
        timestamp: new Date(),
      }));
    });

    socket.on('disconnect', () => {
      console.log('WebSocket disconnected');
      setSocketConnected(false);
    });

    socket.on('error', (error: any) => {
      console.error('WebSocket error:', error);
      dispatch(addNotification({
        type: 'error',
        message: 'Connection error - will retry',
        timestamp: new Date(),
      }));
    });

    return () => {
      socket.disconnect();
    };
  }, [location_id, dispatch]);

  // Fetch initial data
  useEffect(() => {
    if (autoRefresh) {
      const interval = setInterval(() => {
        // Trigger data fetch from Redux thunk
        // dispatch(fetchLatestAssessment(location_id));
        // dispatch(fetchHistoricalData(location_id));
        // dispatch(fetchEmergencyEvents(location_id));
      }, 5000); // Refresh every 5 seconds

      return () => clearInterval(interval);
    }
  }, [autoRefresh, location_id, dispatch]);

  // Render loading state
  if (loading && !latestAssessment) {
    return (
      <DashboardContainer>
        <Box display="flex" justifyContent="center" alignItems="center" minHeight="400px">
          <CircularProgress />
        </Box>
      </DashboardContainer>
    );
  }

  // Render error state
  if (error) {
    return (
      <DashboardContainer>
        <Alert severity="error" sx={{ mb: 2 }}>
          <Typography variant="h6">Error loading dashboard</Typography>
          <Typography variant="body2">{error}</Typography>
        </Alert>
      </DashboardContainer>
    );
  }

  // Determine status based on latest assessment
  const getStatusColor = (riskScore: number) => {
    if (riskScore <= 30) return 'success';
    if (riskScore <= 70) return 'warning';
    return 'error';
  };

  const getStatusLabel = (riskScore: number) => {
    if (riskScore <= 30) return 'ALLOWED';
    if (riskScore <= 70) return 'CAUTION';
    return 'DENIED';
  };

  return (
    <DashboardContainer maxWidth="lg">
      {/* Header Status Section */}
      <Box sx={{ mb: 3 }}>
        <Typography variant="h4" gutterBottom sx={{ mb: 2, fontWeight: 600 }}>
          Confined Space Entry Clearance
        </Typography>

        {/* System Status Card */}
        <StatusCard>
          <CardContent>
            <Grid container spacing={2} alignItems="center">
              <Grid item xs={12} sm={6}>
                <Typography color="inherit" gutterBottom>
                  Location: {location_id}
                </Typography>
                <Typography variant="body2" color="rgba(255,255,255,0.8)">
                  Last Update:{' '}
                  {latestAssessment?.timestamp
                    ? new Date(latestAssessment.timestamp).toLocaleTimeString()
                    : 'N/A'}
                </Typography>
              </Grid>
              <Grid item xs={12} sm={6} sx={{ display: 'flex', gap: 1 }}>
                <Chip
                  icon={socketConnected ? CheckCircleIcon : ErrorOutlineIcon}
                  label={socketConnected ? 'Connected' : 'Disconnected'}
                  color={socketConnected ? 'success' : 'error'}
                  variant="outlined"
                  sx={{ color: 'white', borderColor: 'rgba(255,255,255,0.5)' }}
                />
              </Grid>
            </Grid>
          </CardContent>
        </StatusCard>
      </Box>

      {/* Main Risk Assessment Section */}
      <Grid container spacing={3}>
        {/* Risk Meter (Large) */}
        <Grid item xs={12} md={6}>
          <Paper sx={{ p: 3, height: '100%' }}>
            <Typography variant="h6" gutterBottom>
              Current Risk Assessment
            </Typography>
            {latestAssessment && (
              <>
                <Box sx={{ display: 'flex', justifyContent: 'center', my: 3 }}>
                  <RiskMeter
                    riskScore={latestAssessment.risk_score}
                    statusColor={getStatusColor(latestAssessment.risk_score)}
                  />
                </Box>
                <Divider sx={{ my: 2 }} />
                <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <Typography variant="body2" color="textSecondary">
                    Entry Decision:
                  </Typography>
                  <Chip
                    label={getStatusLabel(latestAssessment.risk_score)}
                    color={getStatusColor(latestAssessment.risk_score) as any}
                    icon={
                      getStatusColor(latestAssessment.risk_score) === 'success'
                        ? CheckCircleIcon
                        : getStatusColor(latestAssessment.risk_score) === 'warning'
                          ? WarningIcon
                          : ErrorOutlineIcon
                    }
                  />
                </Box>
                <Typography variant="body2" sx={{ mt: 1 }}>
                  Confidence: {(latestAssessment.overall_confidence * 100).toFixed(1)}%
                </Typography>
              </>
            )}
          </Paper>
        </Grid>

        {/* Alert Panel */}
        <Grid item xs={12} md={6}>
          <AlertPanel emergencyEvents={emergencyEvents} />
        </Grid>
      </Grid>

      {/* Sensor Data Section */}
      <SensorGrid container spacing={3} sx={{ mt: 2 }}>
        <Grid item xs={12}>
          <Typography variant="h6" sx={{ mb: 2 }}>
            Environmental Sensors
          </Typography>
        </Grid>
        {latestAssessment?.sensor_reading && (
          <>
            <Grid item xs={12} sm={6} md={4}>
              <SensorDisplay
                label="Methane (CH4)"
                value={latestAssessment.sensor_reading.methane_ppm}
                unit="ppm"
                threshold={5000}
                critical={latestAssessment.sensor_reading.methane_ppm > 5000}
              />
            </Grid>
            <Grid item xs={12} sm={6} md={4}>
              <SensorDisplay
                label="H₂S"
                value={latestAssessment.sensor_reading.hydrogen_sulfide_ppm}
                unit="ppm"
                threshold={100}
                critical={latestAssessment.sensor_reading.hydrogen_sulfide_ppm > 100}
              />
            </Grid>
            <Grid item xs={12} sm={6} md={4}>
              <SensorDisplay
                label="Oxygen (O₂)"
                value={latestAssessment.sensor_reading.oxygen_percent}
                unit="%"
                threshold={19.5}
                critical={latestAssessment.sensor_reading.oxygen_percent < 19.5}
              />
            </Grid>
            <Grid item xs={12} sm={6} md={4}>
              <SensorDisplay
                label="Temperature"
                value={latestAssessment.sensor_reading.temperature_celsius}
                unit="°C"
                threshold={60}
              />
            </Grid>
            <Grid item xs={12} sm={6} md={4}>
              <SensorDisplay
                label="Humidity"
                value={latestAssessment.sensor_reading.humidity_percent}
                unit="%"
                threshold={95}
              />
            </Grid>
            <Grid item xs={12} sm={6} md={4}>
              <SensorDisplay
                label="Water Level"
                value={latestAssessment.sensor_reading.water_level_cm}
                unit="cm"
                threshold={50}
              />
            </Grid>
          </>
        )}
      </SensorGrid>

      {/* Historical Data Chart */}
      <MetricGrid container spacing={3} sx={{ mt: 2 }}>
        <Grid item xs={12}>
          <Paper sx={{ p: 3 }}>
            <Typography variant="h6" gutterBottom>
              Historical Risk Trend (24 Hours)
            </Typography>
            {historicalData && <HistoricalChart data={historicalData} />}
          </Paper>
        </Grid>
      </MetricGrid>
    </DashboardContainer>
  );
};

export default Dashboard;
