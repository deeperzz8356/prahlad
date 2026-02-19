/**
 * API service for communicating with the backend
 */

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';
const API_PREFIX = '/api/v1';

export interface SensorReading {
  timestamp: string;
  methane_ppm: number;
  hydrogen_sulfide_ppm: number;
  carbon_monoxide_ppm: number;
  oxygen_percent: number;
  temperature_celsius: number;
  humidity_percent: number;
  pressure_hpa: number;
  water_level_cm: number;
  quality_score: number;
}

export interface RiskAssessmentData {
  risk_score: number;
  entry_decision: string;
  confidence: number;
  status_color: string;
  timestamp: string;
  emergency_override: boolean;
}

export interface LatestAssessmentResponse {
  location_id: string;
  sensor_reading: SensorReading;
  risk_assessment: RiskAssessmentData;
}

export interface EmergencyEventResponse {
  timestamp: string;
  location_id: string;
  device_id: string;
  triggered_by: string;
  violations: string[];
  resolved: boolean;
}

class ApiService {
  private baseUrl: string;

  constructor() {
    this.baseUrl = `${API_BASE_URL}${API_PREFIX}`;
  }

  async getLatestAssessment(locationId: string): Promise<LatestAssessmentResponse> {
    const response = await fetch(`${this.baseUrl}/latest/${locationId}`);
    if (!response.ok) {
      throw new Error(`Failed to fetch latest assessment: ${response.statusText}`);
    }
    return response.json();
  }

  async getHistoricalData(locationId: string, hours: number = 24): Promise<any> {
    const response = await fetch(`${this.baseUrl}/historical/${locationId}?hours=${hours}`);
    if (!response.ok) {
      throw new Error(`Failed to fetch historical data: ${response.statusText}`);
    }
    return response.json();
  }

  async getEmergencyEvents(locationId: string): Promise<EmergencyEventResponse[]> {
    const response = await fetch(`${this.baseUrl}/emergencies/${locationId}`);
    if (!response.ok) {
      throw new Error(`Failed to fetch emergency events: ${response.statusText}`);
    }
    return response.json();
  }

  async checkHealth(): Promise<any> {
    const response = await fetch(`${API_BASE_URL}/health`);
    if (!response.ok) {
      throw new Error(`Health check failed: ${response.statusText}`);
    }
    return response.json();
  }
}

export const apiService = new ApiService();
