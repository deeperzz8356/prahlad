import React from 'react';
import { Box, Typography, Container, Paper } from '@mui/material';

export const SimpleDashboard: React.FC<{ location_id: string }> = ({ location_id }) => {
  return (
    <Container maxWidth="lg" sx={{ py: 4 }}>
      <Paper sx={{ p: 4, background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)', color: 'white' }}>
        <Typography variant="h3" sx={{ mb: 2, fontWeight: 700 }}>
          🛡️ Test Dashboard
        </Typography>
        <Typography variant="h6">
          If you can see this, the basic rendering works!
        </Typography>
        <Typography variant="body1" sx={{ mt: 2 }}>
          Location: {location_id}
        </Typography>
        <Box sx={{ mt: 3, p: 2, background: 'rgba(255,255,255,0.1)', borderRadius: 2 }}>
          <Typography variant="body2">
            This is a test message to verify the component is rendering.
          </Typography>
        </Box>
      </Paper>
    </Container>
  );
};

export default SimpleDashboard;
