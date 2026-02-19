"""
Main API router for version 1 of the AI-Based Confined Space Entry Clearance System.

This module aggregates all API endpoints and provides the main router
that is included in the FastAPI application.
"""

from fastapi import APIRouter

from app.api.v1.endpoints import risk_assessment

# Create the main API router
api_router = APIRouter()

# Include the risk assessment router (includes all endpoints)
api_router.include_router(
    risk_assessment.router,
    prefix="",
    tags=["Risk Assessment"]
)