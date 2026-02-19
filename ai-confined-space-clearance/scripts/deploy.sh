#!/bin/bash

# AI-Based Confined Space Entry Clearance System - Deployment Script
# Usage: ./deploy.sh [environment] [options]

set -e  # Exit on error
set -u  # Exit on undefined variable

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
ENVIRONMENT="${1:-development}"
COMPOSE_FILE=""

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Logging functions
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Help function
show_help() {
    cat << EOF
AI-Based Confined Space Entry Clearance System - Deployment Script

Usage: $0 [ENVIRONMENT] [OPTIONS]

ENVIRONMENTS:
    development     Deploy development environment (default)
    production      Deploy production environment with monitoring
    testing         Deploy testing environment

OPTIONS:
    --build         Force rebuild of all containers
    --pull          Pull latest images before deployment
    --logs          Show logs after deployment
    --help          Show this help message

EXAMPLES:
    $0                          # Deploy development environment
    $0 production --build       # Deploy production with rebuild
    $0 development --logs       # Deploy dev and show logs

SAFETY NOTICE:
This script deploys a safety-critical system. Always test in development
environment before deploying to production.
EOF
}

# Check prerequisites
check_prerequisites() {
    log_info "Checking prerequisites..."
    
    # Check Docker
    if ! command -v docker &> /dev/null; then
        log_error "Docker is not installed or not in PATH"
        exit 1
    fi
    
    # Check Docker Compose
    if ! command -v docker-compose &> /dev/null; then
        log_error "Docker Compose is not installed or not in PATH"
        exit 1
    fi
    
    # Check if Docker daemon is running
    if ! docker info &> /dev/null; then
        log_error "Docker daemon is not running"
        exit 1
    fi
    
    log_success "Prerequisites check passed"
}

# Set compose file based on environment
set_compose_file() {
    case "$ENVIRONMENT" in
        "development")
            COMPOSE_FILE="docker-compose.yml"
            ;;
        "production")
            COMPOSE_FILE="docker-compose.yml"
            export COMPOSE_PROFILES="production,monitoring"
            ;;
        "testing")
            COMPOSE_FILE="docker-compose.yml"
            export COMPOSE_PROFILES="testing"
            ;;
        *)
            log_error "Unknown environment: $ENVIRONMENT"
            log_info "Valid environments: development, production, testing"
            exit 1
            ;;
    esac
    
    log_info "Using compose file: $COMPOSE_FILE"
    log_info "Environment: $ENVIRONMENT"
}

# Create environment file if it doesn't exist
setup_environment() {
    log_info "Setting up environment configuration..."
    
    ENV_FILE="$PROJECT_DIR/.env"
    ENV_EXAMPLE="$PROJECT_DIR/.env.example"
    
    if [[ ! -f "$ENV_FILE" ]]; then
        if [[ -f "$ENV_EXAMPLE" ]]; then
            log_warning ".env file not found, copying from .env.example"
            cp "$ENV_EXAMPLE" "$ENV_FILE"
            log_warning "Please review and update $ENV_FILE with your configuration"
        else
            log_error "No .env file found and no .env.example to copy from"
            exit 1
        fi
    fi
    
    # Validate critical environment variables
    source "$ENV_FILE"
    
    if [[ -z "${MONGODB_ROOT_PASSWORD:-}" ]]; then
        log_error "MONGODB_ROOT_PASSWORD not set in .env file"
        exit 1
    fi
    
    if [[ -z "${JWT_SECRET_KEY:-}" ]]; then
        log_error "JWT_SECRET_KEY not set in .env file"
        exit 1
    fi
    
    log_success "Environment configuration validated"
}

# Build or pull images
handle_images() {
    cd "$PROJECT_DIR"
    
    if [[ "${BUILD:-false}" == "true" ]]; then
        log_info "Building images..."
        docker-compose -f "$COMPOSE_FILE" build --no-cache
        log_success "Images built successfully"
    elif [[ "${PULL:-false}" == "true" ]]; then
        log_info "Pulling latest images..."
        docker-compose -f "$COMPOSE_FILE" pull
        log_success "Images pulled successfully"
    fi
}

# Deploy services
deploy_services() {
    cd "$PROJECT_DIR"
    
    log_info "Deploying services..."
    
    # Stop existing services
    docker-compose -f "$COMPOSE_FILE" down
    
    # Start services
    docker-compose -f "$COMPOSE_FILE" up -d
    
    log_success "Services deployed successfully"
}

# Wait for services to be healthy
wait_for_services() {
    log_info "Waiting for services to be healthy..."
    
    local max_attempts=30
    local attempt=1
    
    while [[ $attempt -le $max_attempts ]]; do
        if docker-compose -f "$COMPOSE_FILE" ps | grep -q "unhealthy"; then
            log_info "Attempt $attempt/$max_attempts: Some services are still starting..."
            sleep 10
            ((attempt++))
        else
            log_success "All services are healthy"
            return 0
        fi
    done
    
    log_error "Services failed to become healthy within expected time"
    docker-compose -f "$COMPOSE_FILE" ps
    return 1
}

# Show deployment status
show_status() {
    log_info "Deployment status:"
    docker-compose -f "$COMPOSE_FILE" ps
    
    echo ""
    log_info "Service URLs:"
    echo "  Frontend:  http://localhost:3000"
    echo "  Backend:   http://localhost:8000"
    echo "  API Docs:  http://localhost:8000/docs"
    
    if [[ "$ENVIRONMENT" == "production" ]]; then
        echo "  Grafana:   http://localhost:3001"
        echo "  Prometheus: http://localhost:9090"
    fi
}

# Show logs
show_logs() {
    if [[ "${LOGS:-false}" == "true" ]]; then
        log_info "Showing service logs (Ctrl+C to exit)..."
        docker-compose -f "$COMPOSE_FILE" logs -f
    fi
}

# Cleanup function
cleanup() {
    log_info "Cleaning up..."
    # Add any cleanup tasks here
}

# Main deployment function
main() {
    # Parse command line arguments
    BUILD=false
    PULL=false
    LOGS=false
    
    while [[ $# -gt 0 ]]; do
        case $1 in
            --build)
                BUILD=true
                shift
                ;;
            --pull)
                PULL=true
                shift
                ;;
            --logs)
                LOGS=true
                shift
                ;;
            --help)
                show_help
                exit 0
                ;;
            *)
                if [[ -z "${ENVIRONMENT:-}" ]]; then
                    ENVIRONMENT="$1"
                fi
                shift
                ;;
        esac
    done
    
    # Set default environment if not provided
    ENVIRONMENT="${ENVIRONMENT:-development}"
    
    # Trap cleanup on exit
    trap cleanup EXIT
    
    log_info "Starting deployment of AI-Based Confined Space Entry Clearance System"
    log_warning "⚠️  SAFETY CRITICAL SYSTEM - Ensure proper testing before production use"
    
    # Execute deployment steps
    check_prerequisites
    set_compose_file
    setup_environment
    handle_images
    deploy_services
    wait_for_services
    show_status
    show_logs
    
    log_success "Deployment completed successfully!"
    log_info "Please verify system functionality before use in safety-critical applications"
}

# Run main function
main "$@"