import React from 'react';
import { Box, Card, CardContent, Typography, LinearProgress, Chip } from '@mui/material';
import { styled } from '@mui/material/styles';
import WarningIcon from '@mui/icons-material/Warning';
import CheckCircleIcon from '@mui/icons-material/CheckCircle';

interface SensorDisplayProps {
  label: string;
  value: number;
  unit: string;
  threshold?: number;
  critical?: boolean;
  min?: number;
  max?: number;
}

const SensorCard = styled(Card)<{ critical?: boolean }>(({ theme, critical }) => ({
  height: '100%',
  backgroundColor: critical ? 'rgba(244, 67, 54, 0.05)' : 'background.paper',
  borderLeft: critical ? `4px solid ${theme.palette.error.main}` : `4px solid ${theme.palette.divider}`,
  transition: 'all 0.3s ease',
  '&:hover': {
    boxShadow: theme.shadows[8],
    transform: 'translateY(-2px)',
  },
}));

const SensorHeader = styled(Box)(({ theme }) => ({
  display: 'flex',
  justifyContent: 'space-between',
  alignItems: 'center',
  marginBottom: theme.spacing(1),
}));

const ValueDisplay = styled(Box)(({ theme }) => ({
  display: 'flex',
  alignItems: 'baseline',
  gap: theme.spacing(0.5),
  marginBottom: theme.spacing(1.5),
}));

const ValueNumber = styled(Typography)(({ theme }) => ({
  fontSize: '2rem',
  fontWeight: 700,
  fontFamily: 'monospace',
}));

const ProgressBar = styled(LinearProgress)(({ theme }) => ({
  height: 8,
  borderRadius: 4,
  backgroundColor: 'rgba(0, 0, 0, 0.1)',
}));

const ThresholdIndicator = styled(Box)(({ theme }) => ({
  display: 'flex',
  alignItems: 'center',
  gap: theme.spacing(0.5),
  marginTop: theme.spacing(1),
  fontSize: '0.75rem',
  color: theme.palette.text.secondary,
}));

export const SensorDisplay: React.FC<SensorDisplayProps> = ({
  label,
  value,
  unit,
  threshold,
  critical = false,
  min = 0,
  max = threshold ? threshold * 1.5 : 100,
}) => {
  // Calculate progress percentage for visualization
  const getProgressPercentage = (): number => {
    const range = max - min;
    const normalizedValue = Math.max(min, Math.min(max, value));
    return ((normalizedValue - min) / range) * 100;
  };

  // Determine color based on value and threshold
  const getColor = (): string => {
    if (!threshold) return '#2196F3'; // Blue - default
    if (critical || value > threshold) return '#F44336'; // Red - critical
    if (value > threshold * 0.8) return '#FFC107'; // Yellow - warning
    return '#4CAF50'; // Green - safe
  };

  // Format number with appropriate decimals
  const formatValue = (val: number): string => {
    if (val > 1000) return val.toFixed(0);
    if (val > 10) return val.toFixed(1);
    return val.toFixed(2);
  };

  const color = getColor();
  const progress = getProgressPercentage();

  return (
    <SensorCard critical={critical} elevation={critical ? 2 : 1}>
      <CardContent>
        {/* Header with label and status icon */}
        <SensorHeader>
          <Typography variant="h6" sx={{ fontWeight: 600, fontSize: '0.95rem' }}>
            {label}
          </Typography>
          {critical ? (
            <WarningIcon sx={{ color: '#F44336', fontSize: '1.2rem' }} />
          ) : (
            <CheckCircleIcon sx={{ color: '#4CAF50', fontSize: '1.2rem' }} />
          )}
        </SensorHeader>

        {/* Value display */}
        <ValueDisplay>
          <ValueNumber sx={{ color }}>{formatValue(value)}</ValueNumber>
          <Typography variant="body2" sx={{ color, fontWeight: 500 }}>
            {unit}
          </Typography>
        </ValueDisplay>

        {/* Progress bar */}
        <ProgressBar
          variant="determinate"
          value={Math.min(progress, 100)}
          sx={{
            backgroundColor: 'rgba(0,0,0,0.05)',
            '& .MuiLinearProgress-bar': {
              backgroundColor: color,
            },
          }}
        />

        {/* Threshold indicator */}
        {threshold && (
          <ThresholdIndicator>
            <Typography variant="caption">
              Threshold: {formatValue(threshold)} {unit}
            </Typography>
            {critical && (
              <Chip
                label="CRITICAL"
                size="small"
                color="error"
                variant="outlined"
                sx={{ ml: 'auto', height: 20, fontSize: '0.65rem' }}
              />
            )}
          </ThresholdIndicator>
        )}

        {/* Range info */}
        <Typography variant="caption" sx={{ display: 'block', marginTop: 1, color: 'text.secondary' }}>
          Range: {formatValue(min)} - {formatValue(max)} {unit}
        </Typography>
      </CardContent>
    </SensorCard>
  );
};

export default SensorDisplay;
