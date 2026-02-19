"""
Structured logging configuration using structlog.

This module sets up structured logging for the application with support for:
- JSON and text output formats
- Correlation IDs for request tracing
- Performance metrics logging
- Error tracking integration
"""

import logging
import sys
from typing import Any, Dict, Optional

import structlog
from structlog.types import Processor


def add_correlation_id(logger: Any, method_name: str, event_dict: Dict[str, Any]) -> Dict[str, Any]:
    """
    Add correlation ID to log entries for request tracing.
    
    Args:
        logger: The logger instance
        method_name: The logging method name
        event_dict: The event dictionary
        
    Returns:
        Dict[str, Any]: Updated event dictionary with correlation ID
    """
    # Try to get correlation ID from context (will be set by middleware)
    correlation_id = getattr(logger, '_correlation_id', None)
    if correlation_id:
        event_dict['correlation_id'] = correlation_id
    return event_dict


def add_service_info(logger: Any, method_name: str, event_dict: Dict[str, Any]) -> Dict[str, Any]:
    """
    Add service information to log entries.
    
    Args:
        logger: The logger instance
        method_name: The logging method name
        event_dict: The event dictionary
        
    Returns:
        Dict[str, Any]: Updated event dictionary with service info
    """
    event_dict['service'] = 'confined-space-backend'
    event_dict['component'] = logger.name if hasattr(logger, 'name') else 'unknown'
    return event_dict


def setup_logging(log_level: str = "INFO", log_format: str = "json") -> None:
    """
    Configure structured logging for the application.
    
    Args:
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_format: Output format ('json' or 'text')
    """
    
    # Configure standard library logging
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=getattr(logging, log_level.upper()),
    )
    
    # Common processors for all log formats
    common_processors: list[Processor] = [
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        add_correlation_id,
        add_service_info,
    ]
    
    if log_format.lower() == "json":
        # JSON format for production
        processors = common_processors + [
            structlog.processors.format_exc_info,
            structlog.processors.UnicodeDecoder(),
            structlog.processors.JSONRenderer()
        ]
    else:
        # Human-readable format for development
        processors = common_processors + [
            structlog.processors.format_exc_info,
            structlog.processors.UnicodeDecoder(),
            structlog.dev.ConsoleRenderer(colors=True)
        ]
    
    # Configure structlog
    structlog.configure(
        processors=processors,
        wrapper_class=structlog.stdlib.BoundLogger,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )
    
    # Set up specific loggers
    
    # Reduce noise from third-party libraries
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("motor").setLevel(logging.WARNING)
    logging.getLogger("pymongo").setLevel(logging.WARNING)
    
    # Create application logger
    logger = structlog.get_logger(__name__)
    logger.info(
        "Logging configured",
        log_level=log_level,
        log_format=log_format,
    )


class CorrelationIdFilter(logging.Filter):
    """
    Logging filter to add correlation IDs to log records.
    
    This filter can be used with standard library logging
    to add correlation IDs to log entries.
    """
    
    def filter(self, record: logging.LogRecord) -> bool:
        """
        Add correlation ID to log record if available.
        
        Args:
            record: The log record to filter
            
        Returns:
            bool: Always True (don't filter out any records)
        """
        # Try to get correlation ID from context
        correlation_id = getattr(record, 'correlation_id', None)
        if not correlation_id:
            # Try to get from thread-local storage or other context
            correlation_id = 'unknown'
        
        record.correlation_id = correlation_id
        return True


def get_logger(name: str) -> structlog.BoundLogger:
    """
    Get a structured logger instance.
    
    Args:
        name: Logger name (usually __name__)
        
    Returns:
        structlog.BoundLogger: Configured logger instance
    """
    return structlog.get_logger(name)


def set_correlation_id(logger: structlog.BoundLogger, correlation_id: str) -> structlog.BoundLogger:
    """
    Set correlation ID for a logger instance.
    
    Args:
        logger: The logger instance
        correlation_id: The correlation ID to set
        
    Returns:
        structlog.BoundLogger: Logger with correlation ID bound
    """
    return logger.bind(correlation_id=correlation_id)


# Performance logging utilities

def log_performance_metric(
    logger: structlog.BoundLogger,
    operation: str,
    duration_ms: float,
    success: bool = True,
    **kwargs
) -> None:
    """
    Log performance metrics in a structured format.
    
    Args:
        logger: The logger instance
        operation: Name of the operation being measured
        duration_ms: Duration in milliseconds
        success: Whether the operation was successful
        **kwargs: Additional context to include in the log
    """
    logger.info(
        "Performance metric",
        metric_type="performance",
        operation=operation,
        duration_ms=duration_ms,
        success=success,
        **kwargs
    )


def log_security_event(
    logger: structlog.BoundLogger,
    event_type: str,
    user_id: Optional[str] = None,
    ip_address: Optional[str] = None,
    **kwargs
) -> None:
    """
    Log security-related events in a structured format.
    
    Args:
        logger: The logger instance
        event_type: Type of security event
        user_id: User ID if available
        ip_address: Client IP address if available
        **kwargs: Additional context to include in the log
    """
    logger.warning(
        "Security event",
        metric_type="security",
        event_type=event_type,
        user_id=user_id,
        ip_address=ip_address,
        **kwargs
    )


def log_business_event(
    logger: structlog.BoundLogger,
    event_type: str,
    location_id: Optional[str] = None,
    risk_score: Optional[int] = None,
    entry_decision: Optional[str] = None,
    **kwargs
) -> None:
    """
    Log business-related events in a structured format.
    
    Args:
        logger: The logger instance
        event_type: Type of business event
        location_id: Location ID if applicable
        risk_score: Risk score if applicable
        entry_decision: Entry decision if applicable
        **kwargs: Additional context to include in the log
    """
    logger.info(
        "Business event",
        metric_type="business",
        event_type=event_type,
        location_id=location_id,
        risk_score=risk_score,
        entry_decision=entry_decision,
        **kwargs
    )