import React, { useMemo } from 'react';
import { Box, Typography, Paper, CircularProgress } from '@mui/material';
import { styled } from '@mui/material/styles';
import { LineChart, Line, AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, ComposedChart } from 'recharts';

interface ChartDataPoint {
  timestamp: string;
  risk_score: number;
  methane_ppm?: number;
  hydrogen_sulfide_ppm?: number;
  carbon_monoxide_ppm?: number;
  oxygen_percent?: number;
}

interface HistoricalChartProps {
  data?: ChartDataPoint[];
  loading?: boolean;
  timeRange?: '24h' | '7d' | '30d';
}

const ChartContainer = styled(Box)(({ theme }) => ({
  width: '100%',
  height: 400,
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
}));

const LoadingContainer = styled(Box)(({ theme }) => ({
  display: 'flex',
  flexDirection: 'column',
  alignItems: 'center',
  justifyContent: 'center',
  height: 400,
  gap: theme.spacing(2),
}));

const CustomTooltip: React.FC<any> = ({ active, payload, label }) => {
  if (active && payload && payload.length) {
    const data = payload[0].payload;
    const timestamp = new Date(data.timestamp);

    return (
      <Paper
        elevation={3}
        sx={{
          p: 1.5,
          backgroundColor: 'rgba(255, 255, 255, 0.95)',
          border: '1px solid #ccc',
        }}
      >
        <Typography variant="caption" display="block" sx={{ fontWeight: 600 }}>
          {timestamp.toLocaleTimeString()}
        </Typography>
        {payload.map((entry: any, index: number) => (
          <Typography
            key={index}
            variant="caption"
            display="block"
            sx={{ color: entry.color }}
          >
            {entry.name}: {Number(entry.value).toFixed(2)}
          </Typography>
        ))}
      </Paper>
    );
  }

  return null;
};

const processChartData = (data: ChartDataPoint[]): ChartDataPoint[] => {
  if (!data || data.length === 0) return [];

  return data.map((point) => ({
    ...point,
    timestamp: new Date(point.timestamp).toLocaleTimeString([], {
      hour: '2-digit',
      minute: '2-digit',
    }),
  }));
};

export const HistoricalChart: React.FC<HistoricalChartProps> = ({
  data,
  loading = false,
  timeRange = '24h',
}) => {
  const processedData = useMemo(() => processChartData(data || []), [data]);

  if (loading) {
    return (
      <LoadingContainer>
        <CircularProgress />
        <Typography variant="body2" color="textSecondary">
          Loading historical data...
        </Typography>
      </LoadingContainer>
    );
  }

  if (!data || data.length === 0) {
    return (
      <LoadingContainer>
        <Typography variant="h6" color="textSecondary">
          No Data Available
        </Typography>
        <Typography variant="body2" color="textSecondary">
          Historical data will appear here
        </Typography>
      </LoadingContainer>
    );
  }

  return (
    <Box>
      {/* Risk Score Trend */}
      <Box sx={{ mb: 4 }}>
        <Typography variant="subtitle1" sx={{ mb: 2, fontWeight: 600 }}>
          Risk Score Trend
        </Typography>
        <ChartContainer>
          <ResponsiveContainer width="100%" height={300}>
            <ComposedChart data={processedData} margin={{ top: 10, right: 30, left: 0, bottom: 30 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(0,0,0,0.1)" />
              <XAxis
                dataKey="timestamp"
                tick={{ fontSize: 12 }}
                angle={-45}
                textAnchor="end"
                height={80}
              />
              <YAxis
                yAxisId="left"
                label={{ value: 'Risk Score (0-100)', angle: -90, position: 'insideLeft' }}
                domain={[0, 100]}
                tick={{ fontSize: 12 }}
              />
              <Tooltip content={<CustomTooltip />} />
              <Legend />

              {/* Risk score area */}
              <Area
                yAxisId="left"
                type="monotone"
                dataKey="risk_score"
                fill="#FF9800"
                stroke="#F44336"
                strokeWidth={2}
                name="Risk Score"
                isAnimationActive={true}
              />

              {/* Safe zone reference */}
              <Line
                yAxisId="left"
                type="stepAfter"
                dataKey={() => 30}
                stroke="#4CAF50"
                strokeDasharray="5 5"
                name="Safe Threshold"
                dot={false}
              />
              <Line
                yAxisId="left"
                type="stepAfter"
                dataKey={() => 70}
                stroke="#FFC107"
                strokeDasharray="5 5"
                name="Caution Threshold"
                dot={false}
              />
            </ComposedChart>
          </ResponsiveContainer>
        </ChartContainer>
      </Box>

      {/* Gas Sensors Comparison */}
      {data.some((d) => d.methane_ppm !== undefined) && (
        <Box sx={{ mb: 4 }}>
          <Typography variant="subtitle1" sx={{ mb: 2, fontWeight: 600 }}>
            Gas Sensor Levels (ppm)
          </Typography>
          <ChartContainer>
            <ResponsiveContainer width="100%" height={300}>
              <LineChart data={processedData} margin={{ top: 10, right: 30, left: 0, bottom: 30 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(0,0,0,0.1)" />
                <XAxis
                  dataKey="timestamp"
                  tick={{ fontSize: 12 }}
                  angle={-45}
                  textAnchor="end"
                  height={80}
                />
                <YAxis
                  yAxisId="left"
                  label={{ value: 'PPM', angle: -90, position: 'insideLeft' }}
                  tick={{ fontSize: 12 }}
                />
                <Tooltip content={<CustomTooltip />} />
                <Legend />

                {data.some((d) => d.methane_ppm !== undefined) && (
                  <Line
                    yAxisId="left"
                    type="monotone"
                    dataKey="methane_ppm"
                    stroke="#FF5722"
                    strokeWidth={2}
                    name="CH₄ (Methane)"
                    dot={false}
                  />
                )}
                {data.some((d) => d.hydrogen_sulfide_ppm !== undefined) && (
                  <Line
                    yAxisId="left"
                    type="monotone"
                    dataKey="hydrogen_sulfide_ppm"
                    stroke="#9C27B0"
                    strokeWidth={2}
                    name="H₂S"
                    dot={false}
                  />
                )}
                {data.some((d) => d.carbon_monoxide_ppm !== undefined) && (
                  <Line
                    yAxisId="left"
                    type="monotone"
                    dataKey="carbon_monoxide_ppm"
                    stroke="#2196F3"
                    strokeWidth={2}
                    name="CO"
                    dot={false}
                  />
                )}
              </LineChart>
            </ResponsiveContainer>
          </ChartContainer>
        </Box>
      )}

      {/* Oxygen Level */}
      {data.some((d) => d.oxygen_percent !== undefined) && (
        <Box>
          <Typography variant="subtitle1" sx={{ mb: 2, fontWeight: 600 }}>
            Oxygen Level (%)
          </Typography>
          <ChartContainer>
            <ResponsiveContainer width="100%" height={300}>
              <AreaChart data={processedData} margin={{ top: 10, right: 30, left: 0, bottom: 30 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(0,0,0,0.1)" />
                <XAxis
                  dataKey="timestamp"
                  tick={{ fontSize: 12 }}
                  angle={-45}
                  textAnchor="end"
                  height={80}
                />
                <YAxis
                  label={{ value: 'Oxygen %', angle: -90, position: 'insideLeft' }}
                  domain={[0, 25]}
                  tick={{ fontSize: 12 }}
                />
                <Tooltip content={<CustomTooltip />} />
                <Legend />

                <Area
                  type="monotone"
                  dataKey="oxygen_percent"
                  fill="#4CAF50"
                  stroke="#2E7D32"
                  strokeWidth={2}
                  name="O₂ Level"
                  isAnimationActive={true}
                />

                {/* Safe range reference */}
                <Line
                  type="stepAfter"
                  dataKey={() => 19.5}
                  stroke="#F44336"
                  strokeDasharray="5 5"
                  name="Min Safe O₂"
                  dot={false}
                />
              </AreaChart>
            </ResponsiveContainer>
          </ChartContainer>
        </Box>
      )}

      {/* Summary Stats */}
      {processedData.length > 0 && (
        <Box sx={{ mt: 3, p: 2, backgroundColor: 'rgba(0,0,0,0.02)', borderRadius: 1 }}>
          <Typography variant="subtitle2" sx={{ mb: 1, fontWeight: 600 }}>
            Statistics ({timeRange})
          </Typography>
          <Box sx={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(150px, 1fr))', gap: 2 }}>
            {[
              {
                label: 'Avg Risk',
                value: (
                  processedData.reduce((sum, d) => sum + d.risk_score, 0) / processedData.length
                ).toFixed(1),
              },
              {
                label: 'Max Risk',
                value: Math.max(...processedData.map((d) => d.risk_score)).toFixed(1),
              },
              {
                label: 'Min Risk',
                value: Math.min(...processedData.map((d) => d.risk_score)).toFixed(1),
              },
              {
                label: 'Data Points',
                value: processedData.length,
              },
            ].map((stat) => (
              <Box key={stat.label}>
                <Typography variant="caption" color="textSecondary">
                  {stat.label}
                </Typography>
                <Typography variant="h6" sx={{ fontWeight: 700 }}>
                  {stat.value}
                </Typography>
              </Box>
            ))}
          </Box>
        </Box>
      )}
    </Box>
  );
};

export default HistoricalChart;
