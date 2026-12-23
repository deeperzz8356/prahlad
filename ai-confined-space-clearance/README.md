# AI-Based Confined Space Entry Clearance System

An experimental IoT project exploring confined-space risk assessment using sensors and machine learning. Its performance and safety have not been independently validated.

## Safety Notice

This prototype is not validated for safety-critical use. Do not use it to make confined-space entry or life-safety decisions. Follow applicable safety protocols and seek qualified human supervision.

## Features

- Risk-assessment code and sensor data handling
- Multi-sensor monitoring (CH4, H2S, CO, O2, temperature, humidity, pressure, water level)
- Three-tier architecture (ESP32 edge, FastAPI backend, React dashboard)
- Safety fallbacks with emergency rules and confidence thresholds
- Audit trail with MongoDB persistence

## Risk Levels

The following labels are described by the project; they have not been independently validated as safe entry criteria.

| Score | Decision | Description |
|------:|----------|-------------|
| 0-30  | ALLOWED  | Project category; not a safety clearance |
| 31-70 | CAUTION  | Project category; not a safety clearance |
| 71-100| DENIED   | Project category; not a safety clearance |

## Architecture

- ESP32 collects sensor data and enforces local emergency rules.
- Backend ingests data, runs ML inference, and exposes REST and WebSocket APIs.
- Frontend provides real-time monitoring, alerts, and historical views.

## Quick Start

### Backend

```bash
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
TRAIN_MODEL.bat
RUN_BACKEND.bat
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

### Docker (all services)

```bash
docker-compose up -d
```

### URLs

- API: http://localhost:8000
- Swagger UI: http://localhost:8000/docs
- Frontend: http://localhost:3000

## Configuration

### Backend .env

```bash
MONGODB_URL=mongodb://localhost:27017
DATABASE_NAME=confined_space_db
SECRET_KEY=your-secret-key
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
API_V1_PREFIX=/api/v1
CORS_ORIGINS=["http://localhost:3000"]
MODEL_CONFIDENCE_THRESHOLD=0.9
RISK_SCORE_THRESHOLDS={"low": 30, "medium": 70}
MAX_PROCESSING_TIME_MS=1000
DATABASE_QUERY_TIMEOUT_MS=100
```

### Frontend .env.local

```bash
VITE_API_BASE_URL=http://localhost:8000
VITE_WS_BASE_URL=ws://localhost:8000
VITE_AUTH_ENABLED=true
VITE_SESSION_TIMEOUT=30
VITE_ENABLE_HISTORICAL_CHARTS=true
VITE_ENABLE_MULTI_SITE=true
VITE_REFRESH_INTERVAL=3000
```

### ESP32 config.h

Copy `esp32/src/config.h.example` to `esp32/src/config.h` and update:

```cpp
#define WIFI_SSID "your-wifi-network"
#define WIFI_PASSWORD "your-wifi-password"
#define BACKEND_URL "https://your-backend.com"
#define MQTT_BROKER "your-mqtt-broker.com"
#define METHANE_THRESHOLD 5000.0
#define H2S_THRESHOLD 100.0
#define OXYGEN_MIN_THRESHOLD 19.5
```

## API Overview

### REST

- POST /api/v1/assess-risk
- GET /api/v1/historical/{location_id}
- POST /api/v1/calibration
- GET /api/v1/health

### Auth

- POST /api/v1/auth/login
- POST /api/v1/auth/refresh
- GET /api/v1/auth/me

### WebSocket

- WS /ws/{location_id}

## Project Structure

```
ai-confined-space-clearance/
├── backend/              # FastAPI backend + ML + MongoDB integration
├── frontend/             # React TypeScript dashboard
├── esp32/                # ESP32 firmware for sensors and alerts
├── docker-compose.yml    # Full system orchestration
├── docker/               # Docker notes (if needed)
└── scripts/              # Utility scripts
```

## Backend Details

- FastAPI with REST + WebSocket
- MongoDB persistence
- JWT authentication

### Tests

```bash
pytest tests/unit/
pytest tests/integration/
pytest tests/property/
pytest --cov=app tests/
```

### Code Quality

```bash
flake8 app/
black app/
isort app/
mypy app/
```

## Frontend Details

- React 18 + TypeScript + Redux Toolkit
- Real-time updates via WebSocket
- Charts and risk visualization

### Tests

```bash
npm run test
npm run test:integration
npm run test:e2e
npm run test:coverage
```

## ML Module

### Training

```bash
cd backend
python -m app.ml.train_risk_model
```

### Inference

```python
from app.ml import get_inference_service

service = get_inference_service()
risk_score, model_metrics = service.predict_risk_score(sensor_reading)
```

## ESP32 Firmware

### Setup

1. Install PlatformIO in VS Code.
2. Open the `esp32/` folder.
3. Configure `src/config.h`.
4. Build and upload to the device.

### Emergency Rules (Local Fail-safe)

- CH4 > 5000 ppm triggers DENIED state
- H2S > 100 ppm triggers DENIED state
- O2 < 19.5 percent triggers DENIED state

## Docker Usage

```bash
docker-compose up -d
docker-compose logs -f
docker-compose down
```

## Scripts

Available scripts in `scripts/`:

- deploy.sh
- skills.sh

## License

MIT License. See LICENSE.