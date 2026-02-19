import React, { useMemo } from 'react';
import { Box, Typography, keyframes } from '@mui/material';
import { styled } from '@mui/material/styles';

interface RiskMeterProps {
  riskScore: number; // 0-100
  statusColor?: 'success' | 'warning' | 'error';
}

const pulse = keyframes`
  0%, 100% {
    transform: scale(1);
    opacity: 1;
  }
  50% {
    transform: scale(1.05);
    opacity: 0.8;
  }
`;

const MeterContainer = styled(Box)(({ theme }) => ({
  display: 'flex',
  flexDirection: 'column',
  alignItems: 'center',
  gap: theme.spacing(2),
}));

const CircularGauge = styled(Box)(({ theme }) => ({
  position: 'relative',
  width: 240,
  height: 240,
  borderRadius: '50%',
  background: 'radial-gradient(circle at 30% 30%, rgba(255,255,255,0.9), rgba(0,0,0,0.08))',
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
  boxShadow: '0 20px 60px rgba(102, 126, 234, 0.15)',
  border: '1px solid rgba(102, 126, 234, 0.1)',
}));

const ScaleRing = styled(Box)<{ color: string; percentage: number }>(
  ({ theme, color, percentage }) => ({
    position: 'absolute',
    width: 210,
    height: 210,
    borderRadius: '50%',
    border: '14px solid',
    borderColor: color,
    boxSizing: 'border-box',
    backgroundImage: `conic-gradient(${color} 0% ${percentage}%, rgba(200, 200, 200, 0.1) ${percentage}% 100%)`,
    opacity: 0.4,
  })
);

const NeedleContainer = styled(Box)(({ theme }) => ({
  position: 'relative',
  width: 180,
  height: 90,
  transformOrigin: 'center bottom',
  display: 'flex',
  justifyContent: 'center',
  alignItems: 'flex-end',
}));

const Needle = styled(Box)<{ rotation: number }>(({ rotation }) => ({
  position: 'absolute',
  bottom: 0,
  width: 4,
  height: 70,
  backgroundColor: '#333',
  borderRadius: '2px',
  transformOrigin: 'bottom center',
  transform: `rotate(${rotation}deg)`,
  transition: 'transform 0.5s ease-out',
  boxShadow: '0 2px 4px rgba(0,0,0,0.3)',
  zIndex: 10,
  '&::before': {
    content: '""',
    position: 'absolute',
    bottom: -8,
    left: '50%',
    transform: 'translateX(-50%)',
    width: 16,
    height: 16,
    backgroundColor: '#333',
    borderRadius: '50%',
  },
}));

const CenterDot = styled(Box)(({ theme }) => ({
  position: 'absolute',
  bottom: 0,
  width: 8,
  height: 8,
  backgroundColor: '#333',
  borderRadius: '50%',
  zIndex: 11,
}));

const ScaleLabel = styled(Box)(({ theme }) => ({
  position: 'absolute',
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
  fontSize: '0.75rem',
  fontWeight: 600,
  color: theme.palette.text.secondary,
  width: 30,
  height: 30,
}));

export const RiskMeter: React.FC<RiskMeterProps> = ({ riskScore, statusColor = 'error' }) => {
  // Normalize risk score to -90 to +90 degrees for gauge
  const needleRotation = (riskScore / 100) * 180 - 90;

  // Determine color based on risk score
  const getColor = (score: number): string => {
    if (score <= 30) return '#4CAF50'; // Green - ALLOWED
    if (score <= 70) return '#FFC107'; // Yellow - CAUTION
    return '#F44336'; // Red - DENIED
  };

  const getStatusText = (score: number): string => {
    if (score <= 30) return 'SAFE - Entry Allowed';
    if (score <= 70) return 'CAUTION - Review Conditions';
    return 'UNSAFE - Entry Denied';
  };

  const meterColor = getColor(riskScore);
  const statusText = getStatusText(riskScore);

  return (
    <MeterContainer>
      {/* Gauge Visual */}
      <Box sx={{ position: 'relative', width: 220, height: 140 }}>
        {/* Scale background - semicircle */}
        <Box
          sx={{
            position: 'absolute',
            width: '100%',
            height: 110,
            background: 'linear-gradient(to right, #4CAF50 0%, #FFC107 50%, #F44336 100%)',
            borderRadius: '110px 110px 0 0',
            opacity: 0.2,
          }}
        />

        {/* Needle gauge */}
        <Box
          sx={{
            position: 'absolute',
            width: '100%',
            height: 110,
            display: 'flex',
            justifyContent: 'center',
          }}
        >
          <Box
            sx={{
              position: 'relative',
              width: 160,
              height: 80,
              transformOrigin: 'center bottom',
            }}
          >
            {/* Scale markers */}
            {[0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100].map((mark) => {
              const angle = (mark / 100) * Math.PI;
              const x = 80 + 65 * Math.cos(angle - Math.PI / 2);
              const y = 80 + 65 * Math.sin(angle - Math.PI / 2);
              return (
                <Typography
                  key={mark}
                  sx={{
                    position: 'absolute',
                    left: x - 10,
                    top: y - 10,
                    width: 20,
                    height: 20,
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    fontSize: '0.65rem',
                    fontWeight: 700,
                    color: getColor(mark),
                  }}
                >
                  {mark}
                </Typography>
              );
            })}

            {/* Needle */}
            <Needle rotation={needleRotation} />

            {/* Center dot */}
            <CenterDot />
          </Box>
        </Box>
      </Box>

      {/* Score Display */}
      <Box sx={{ textAlign: 'center' }}>
        <Typography variant="h3" sx={{ fontWeight: 700, color: meterColor }}>
          {Math.round(riskScore)}
        </Typography>
        <Typography variant="body1" sx={{ color: meterColor, fontWeight: 600 }}>
          {statusText}
        </Typography>
      </Box>

      {/* Risk Level Indicator */}
      <Box
        sx={{
          display: 'flex',
          gap: 1,
          justifyContent: 'center',
        }}
      >
        {[
          { label: 'LOW', range: '0-30', color: '#4CAF50' },
          { label: 'MEDIUM', range: '31-70', color: '#FFC107' },
          { label: 'HIGH', range: '71-100', color: '#F44336' },
        ].map((level) => (
          <Box
            key={level.label}
            sx={{
              flex: 1,
              p: 1,
              backgroundColor: level.color,
              borderRadius: 1,
              textAlign: 'center',
              opacity: level.color === meterColor ? 1 : 0.3,
              transition: 'opacity 0.3s ease',
            }}
          >
            <Typography variant="caption" sx={{ fontWeight: 700, color: 'white' }}>
              {level.label}
            </Typography>
            <Typography variant="caption" sx={{ display: 'block', color: 'white', fontSize: '0.7rem' }}>
              {level.range}
            </Typography>
          </Box>
        ))}
      </Box>
    </MeterContainer>
  );
};

export default RiskMeter;
