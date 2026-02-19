import { createSlice, PayloadAction } from '@reduxjs/toolkit';

export interface RiskAssessment {
  assessment_id: string;
  location_id: string;
  timestamp: string;
  risk_level: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
  risk_score: number;
  hazards: Array<{
    id: string;
    type: string;
    severity: string;
    description: string;
  }>;
  recommendations: string[];
  confidence: number;
}

export interface SensorData {
  sensor_id: string;
  reading_type: string;
  value: number;
  unit: string;
  timestamp: string;
}

export interface EmergencyEvent {
  event_id: string;
  timestamp: string;
  location_id: string;
  event_type: string;
  severity: string;
  details: string;
}

export interface Notification {
  type: 'success' | 'error' | 'warning' | 'info';
  message: string;
  timestamp: Date;
}

export interface RiskState {
  latestAssessment: RiskAssessment | null;
  historicalData: RiskAssessment[];
  emergencyEvents: EmergencyEvent[];
  notifications: Notification[];
  loading: boolean;
  error: string | null;
}

const initialState: RiskState = {
  latestAssessment: null,
  historicalData: [],
  emergencyEvents: [],
  notifications: [],
  loading: false,
  error: null,
};

const riskSlice = createSlice({
  name: 'risk',
  initialState,
  reducers: {
    setLatestAssessment: (state, action: PayloadAction<RiskAssessment>) => {
      state.latestAssessment = action.payload;
    },
    setHistoricalData: (state, action: PayloadAction<RiskAssessment[]>) => {
      state.historicalData = action.payload;
    },
    addHistoricalData: (state, action: PayloadAction<RiskAssessment>) => {
      state.historicalData.push(action.payload);
    },
    setEmergencyEvents: (state, action: PayloadAction<EmergencyEvent[]>) => {
      state.emergencyEvents = action.payload;
    },
    addEmergencyEvent: (state, action: PayloadAction<EmergencyEvent>) => {
      state.emergencyEvents.unshift(action.payload);
    },
    addNotification: (state, action: PayloadAction<Notification>) => {
      state.notifications.push(action.payload);
    },
    clearNotification: (state, action: PayloadAction<number>) => {
      state.notifications.splice(action.payload, 1);
    },
    setLoading: (state, action: PayloadAction<boolean>) => {
      state.loading = action.payload;
    },
    setError: (state, action: PayloadAction<string | null>) => {
      state.error = action.payload;
    },
  },
});

export const {
  setLatestAssessment,
  setHistoricalData,
  addHistoricalData,
  setEmergencyEvents,
  addEmergencyEvent,
  addNotification,
  clearNotification,
  setLoading,
  setError,
} = riskSlice.actions;

export default riskSlice.reducer;
