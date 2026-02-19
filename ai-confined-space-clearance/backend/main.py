"""
AI-Based Confined Space Entry Clearance System - FastAPI Backend

This is the main entry point for the FastAPI backend that provides:
- Real-time risk assessment using AI/ML models
- RESTful API endpoints for sensor data processing
- WebSocket support for real-time dashboard updates
- JWT authentication and role-based access control
- MongoDB integration for data storage
- Performance monitoring and health checks

Author: AI-Based Confined Space Entry Clearance System
Version: 1.0.0
"""

import logging
import sys
from contextlib import asynccontextmanager
from typing import AsyncGenerator

import structlog
import uvicorn
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from prometheus_client import make_asgi_app
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.config import get_settings
from app.core.database import init_database, close_database
from app.core.logging import setup_logging
from app.api.v1.api import api_router
from app.core.exceptions import (
    SensorDataValidationError,
    RiskAssessmentError,
    DatabaseConnectionError,
    AuthenticationError,
)

# Initialize settings
settings = get_settings()

# Setup structured logging
setup_logging(settings.LOG_LEVEL, settings.LOG_FORMAT)
logger = structlog.get_logger(__name__)


class ProcessTimeMiddleware(BaseHTTPMiddleware):
    """Middleware to track request processing time for performance monitoring."""
    
    async def dispatch(self, request: Request, call_next):
        import time
        start_time = time.time()
        
        response = await call_next(request)
        
        process_time = time.time() - start_time
        response.headers["X-Process-Time"] = str(process_time)
        
        # Log slow requests
        if process_time > 1.0:  # Log requests taking more than 1 second
            logger.warning(
                "Slow request detected",
                path=request.url.path,
                method=request.method,
                process_time=process_time,
            )
        
        return response


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    Application lifespan manager for startup and shutdown events.
    
    Handles:
    - Database connection initialization
    - ML model loading (future implementation)
    - Resource cleanup on shutdown
    """
    logger.info("Starting AI-Based Confined Space Entry Clearance System")
    
    try:
        # Initialize database connection
        await init_database()
        logger.info("Database connection established")
        
        # TODO: Initialize ML models when implemented
        # await init_ml_models()
        
        logger.info("Application startup completed successfully")
        
        yield
        
    except Exception as e:
        logger.error("Failed to start application", error=str(e))
        raise
    finally:
        # Cleanup resources
        logger.info("Shutting down application")
        await close_database()
        logger.info("Application shutdown completed")


def create_application() -> FastAPI:
    """
    Create and configure the FastAPI application.
    
    Returns:
        FastAPI: Configured FastAPI application instance
    """
    
    app = FastAPI(
        title=settings.PROJECT_NAME,
        description=settings.DESCRIPTION,
        version=settings.VERSION,
        openapi_url=f"{settings.API_V1_PREFIX}/openapi.json",
        docs_url=f"{settings.API_V1_PREFIX}/docs",
        redoc_url=f"{settings.API_V1_PREFIX}/redoc",
        lifespan=lifespan,
    )
    
    # Add security middleware
    if settings.TRUSTED_HOSTS:
        app.add_middleware(
            TrustedHostMiddleware,
            allowed_hosts=settings.TRUSTED_HOSTS
        )
    
    # Add CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=settings.CORS_ALLOW_CREDENTIALS,
        allow_methods=settings.CORS_ALLOW_METHODS,
        allow_headers=settings.CORS_ALLOW_HEADERS,
    )
    
    # Add performance monitoring middleware
    app.add_middleware(ProcessTimeMiddleware)
    
    # Include API routes
    app.include_router(api_router, prefix=settings.API_V1_PREFIX)
    
    # Add Prometheus metrics endpoint
    if settings.ENABLE_METRICS:
        metrics_app = make_asgi_app()
        app.mount("/metrics", metrics_app)
    
    # Global exception handlers
    @app.exception_handler(SensorDataValidationError)
    async def sensor_validation_exception_handler(request: Request, exc: SensorDataValidationError):
        logger.error("Sensor data validation error", error=str(exc), path=request.url.path)
        return JSONResponse(
            status_code=400,
            content={
                "error": "Sensor Data Validation Error",
                "message": str(exc),
                "type": "sensor_validation_error"
            }
        )
    
    @app.exception_handler(RiskAssessmentError)
    async def risk_assessment_exception_handler(request: Request, exc: RiskAssessmentError):
        logger.error("Risk assessment error", error=str(exc), path=request.url.path)
        return JSONResponse(
            status_code=500,
            content={
                "error": "Risk Assessment Error",
                "message": str(exc),
                "type": "risk_assessment_error"
            }
        )
    
    @app.exception_handler(DatabaseConnectionError)
    async def database_exception_handler(request: Request, exc: DatabaseConnectionError):
        logger.error("Database connection error", error=str(exc), path=request.url.path)
        return JSONResponse(
            status_code=503,
            content={
                "error": "Database Connection Error",
                "message": "Service temporarily unavailable",
                "type": "database_error"
            }
        )
    
    @app.exception_handler(AuthenticationError)
    async def authentication_exception_handler(request: Request, exc: AuthenticationError):
        logger.warning("Authentication error", error=str(exc), path=request.url.path)
        return JSONResponse(
            status_code=401,
            content={
                "error": "Authentication Error",
                "message": str(exc),
                "type": "authentication_error"
            }
        )
    
    # Health check endpoint
    @app.get("/health")
    async def health_check():
        """Basic health check endpoint."""
        return {
            "status": "healthy",
            "service": settings.PROJECT_NAME,
            "version": settings.VERSION,
            "environment": settings.ENVIRONMENT
        }
    
    # Root endpoint
    @app.get("/")
    async def root():
        """Root endpoint with basic service information."""
        return {
            "message": "AI-Based Confined Space Entry Clearance System API",
            "version": settings.VERSION,
            "docs": f"{settings.API_V1_PREFIX}/docs",
            "health": "/health"
        }
    
    return app


# Create the FastAPI application
app = create_application()


if __name__ == "__main__":
    """
    Run the application directly with uvicorn for development.
    
    For production, use gunicorn with uvicorn workers:
    gunicorn main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
    """
    
    logger.info("Starting development server")
    
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.RELOAD,
        log_level=settings.LOG_LEVEL.lower(),
        workers=1 if settings.RELOAD else settings.WORKERS,
    )
    from fastapi import FastAPI, UploadFile, File
import uuid
import os

from app.ml.corrosion_inference import run_corrosion_inference

app = FastAPI()

@app.post("/predict/corrosion")
async def predict_corrosion(file: UploadFile = File(...)):
    temp_name = f"temp_{uuid.uuid4().hex}.jpg"

    with open(temp_name, "wb") as f:
        f.write(await file.read())

    result = run_corrosion_inference(temp_name)

    os.remove(temp_name)
    return result
