import React, { useState } from 'react';
import { Box, Card, CardContent, CardHeader, Typography, List, ListItem, ListItemIcon, ListItemText, Collapse, Button, Chip } from '@mui/material';
import { styled } from '@mui/material/styles';
import ExpandMoreIcon from '@mui/icons-material/ExpandMore';
import ErrorIcon from '@mui/icons-material/Error';
import WarningIcon from '@mui/icons-material/Warning';
import InfoIcon from '@mui/icons-material/Info';
import AccessTimeIcon from '@mui/icons-material/AccessTime';
import CloseIcon from '@mui/icons-material/Close';

interface EmergencyEvent {
  id: string;
  timestamp: string;
  severity: 'critical' | 'warning' | 'info';
  title: string;
  description: string;
  sensorType?: string;
  value?: number;
  threshold?: number;
  resolved?: boolean;
  resolutionTime?: string;
}

interface AlertPanelProps {
  emergencyEvents?: EmergencyEvent[];
}

const AlertCard = styled(Card)(({ theme }) => ({
  height: '100%',
  display: 'flex',
  flexDirection: 'column',
  backgroundColor: 'rgba(0, 0, 0, 0.02)',
}));

const AlertHeader = styled(CardHeader)(({ theme }) => ({
  backgroundColor: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
  color: 'white',
  paddingBottom: theme.spacing(1.5),
}));

const AlertList = styled(List)(({ theme }) => ({
  flex: 1,
  overflow: 'auto',
  maxHeight: 400,
  '&::-webkit-scrollbar': {
    width: '6px',
  },
  '&::-webkit-scrollbar-track': {
    background: 'rgba(0,0,0,0.05)',
  },
  '&::-webkit-scrollbar-thumb': {
    background: 'rgba(0,0,0,0.2)',
    borderRadius: '3px',
  },
}));

const AlertListItem = styled(ListItem)<{ severity?: string }>(({ severity }) => {
  const colors = {
    critical: '#F44336',
    warning: '#FFC107',
    info: '#2196F3',
  };

  return {
    borderLeft: `4px solid ${colors[severity as keyof typeof colors] || colors.info}`,
    backgroundColor: `${colors[severity as keyof typeof colors] || colors.info}15`,
    marginBottom: 8,
    borderRadius: '4px',
    transition: 'all 0.3s ease',
    '&:hover': {
      backgroundColor: `${colors[severity as keyof typeof colors] || colors.info}25`,
      paddingLeft: '12px',
    },
  };
});

const ExpandMore = styled((props: any) => {
  const { expand, ...other } = props;
  return <Box {...other} />;
})<{ expand: boolean }>(({ theme, expand }) => ({
  transform: !expand ? 'rotate(0deg)' : 'rotate(180deg)',
  marginLeft: 'auto',
  transition: theme.transitions.create('transform', {
    duration: theme.transitions.duration.shortest,
  }),
}));

const AlertStats = styled(Box)(({ theme }) => ({
  display: 'flex',
  gap: theme.spacing(1),
  padding: theme.spacing(1),
  flexWrap: 'wrap',
}));

const StatChip = styled(Chip)(({ theme }) => ({
  flex: '1 1 calc(50% - 4px)',
  minWidth: 100,
}));

const EmptyState = styled(Box)(({ theme }) => ({
  display: 'flex',
  flexDirection: 'column',
  alignItems: 'center',
  justifyContent: 'center',
  padding: theme.spacing(3),
  color: theme.palette.text.secondary,
  minHeight: 200,
}));

const SeverityIcon: React.FC<{ severity: string }> = ({ severity }) => {
  switch (severity) {
    case 'critical':
      return <ErrorIcon sx={{ color: '#F44336' }} />;
    case 'warning':
      return <WarningIcon sx={{ color: '#FFC107' }} />;
    default:
      return <InfoIcon sx={{ color: '#2196F3' }} />;
  }
};

const getSeverityColor = (severity: string): 'error' | 'warning' | 'info' => {
  switch (severity) {
    case 'critical':
      return 'error';
    case 'warning':
      return 'warning';
    default:
      return 'info';
  }
};

export const AlertPanel: React.FC<AlertPanelProps> = ({ emergencyEvents = [] }) => {
  const [expandedItems, setExpandedItems] = useState<Set<string>>(new Set());

  const toggleExpand = (id: string) => {
    const newExpanded = new Set(expandedItems);
    if (newExpanded.has(id)) {
      newExpanded.delete(id);
    } else {
      newExpanded.add(id);
    }
    setExpandedItems(newExpanded);
  };

  // Calculate statistics
  const criticalCount = emergencyEvents.filter((e) => e.severity === 'critical').length;
  const warningCount = emergencyEvents.filter((e) => e.severity === 'warning').length;
  const resolvedCount = emergencyEvents.filter((e) => e.resolved).length;

  const formatTime = (isoTime: string): string => {
    const date = new Date(isoTime);
    const now = new Date();
    const diffMs = now.getTime() - date.getTime();
    const diffMins = Math.floor(diffMs / 60000);

    if (diffMins < 1) return 'just now';
    if (diffMins < 60) return `${diffMins}m ago`;
    const diffHours = Math.floor(diffMins / 60);
    if (diffHours < 24) return `${diffHours}h ago`;
    const diffDays = Math.floor(diffHours / 24);
    return `${diffDays}d ago`;
  };

  return (
    <AlertCard>
      <AlertHeader
        title="System Alerts & Events"
        subheader={
          emergencyEvents.length > 0
            ? `${emergencyEvents.length} event${emergencyEvents.length !== 1 ? 's' : ''}`
            : 'No active alerts'
        }
      />

      <CardContent sx={{ pb: 0 }}>
        {/* Statistics */}
        {emergencyEvents.length > 0 && (
          <AlertStats>
            <StatChip
              label={`${criticalCount} Critical`}
              color="error"
              variant={criticalCount > 0 ? 'filled' : 'outlined'}
              size="small"
            />
            <StatChip
              label={`${warningCount} Warnings`}
              color="warning"
              variant={warningCount > 0 ? 'filled' : 'outlined'}
              size="small"
            />
            <StatChip
              label={`${resolvedCount} Resolved`}
              color="success"
              variant={resolvedCount > 0 ? 'filled' : 'outlined'}
              size="small"
            />
          </AlertStats>
        )}

        {/* Alert List */}
        {emergencyEvents.length > 0 ? (
          <AlertList>
            {emergencyEvents.map((event) => (
              <React.Fragment key={event.id}>
                <AlertListItem severity={event.severity}>
                  <ListItemIcon sx={{ minWidth: 40 }}>
                    <SeverityIcon severity={event.severity} />
                  </ListItemIcon>

                  <ListItemText
                    primary={
                      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 1 }}>
                        <Typography variant="subtitle2" sx={{ fontWeight: 600 }}>
                          {event.title}
                        </Typography>
                        {event.resolved && (
                          <Chip label="Resolved" size="small" color="success" variant="outlined" />
                        )}
                      </Box>
                    }
                    secondary={
                      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mt: 0.5 }}>
                        <AccessTimeIcon sx={{ fontSize: '0.9rem' }} />
                        <Typography variant="caption">{formatTime(event.timestamp)}</Typography>
                      </Box>
                    }
                  />

                  <ExpandMore
                    expand={expandedItems.has(event.id)}
                    onClick={() => toggleExpand(event.id)}
                    sx={{ cursor: 'pointer' }}
                  >
                    <ExpandMoreIcon />
                  </ExpandMore>
                </AlertListItem>

                {/* Expanded details */}
                <Collapse in={expandedItems.has(event.id)} timeout="auto" unmountOnExit>
                  <Box
                    sx={{
                      pl: 4,
                      pr: 2,
                      py: 1,
                      mb: 1,
                      backgroundColor: 'rgba(0,0,0,0.02)',
                      borderRadius: '4px',
                      ml: 1,
                      mr: 1,
                    }}
                  >
                    <Typography variant="body2" sx={{ mb: 1 }}>
                      {event.description}
                    </Typography>

                    {event.sensorType && (
                      <Box sx={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 1, fontSize: '0.85rem' }}>
                        <Typography variant="caption">
                          <strong>Sensor:</strong> {event.sensorType}
                        </Typography>
                        {event.value !== undefined && (
                          <Typography variant="caption">
                            <strong>Value:</strong> {event.value.toFixed(2)}
                          </Typography>
                        )}
                        {event.threshold !== undefined && (
                          <Typography variant="caption">
                            <strong>Threshold:</strong> {event.threshold.toFixed(2)}
                          </Typography>
                        )}
                        {event.resolutionTime && (
                          <Typography variant="caption">
                            <strong>Resolved:</strong> {formatTime(event.resolutionTime)}
                          </Typography>
                        )}
                      </Box>
                    )}
                  </Box>
                </Collapse>
              </React.Fragment>
            ))}
          </AlertList>
        ) : (
          <EmptyState>
            <InfoIcon sx={{ fontSize: 48, mb: 1, opacity: 0.5 }} />
            <Typography variant="h6" sx={{ mb: 1 }}>
              No Active Alerts
            </Typography>
            <Typography variant="body2">All systems operating normally</Typography>
          </EmptyState>
        )}
      </CardContent>
    </AlertCard>
  );
};

export default AlertPanel;
