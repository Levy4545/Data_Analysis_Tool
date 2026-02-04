"""
Configuration file for the Enhanced XML Product Data Extraction System
Customize settings here to match your business requirements.
"""

import os
from datetime import timedelta

# ============================================================================
# SYSTEM PATHS & SETTINGS
# ============================================================================

# Base path for all data
BASE_PATH = os.path.expanduser("~/Desktop/Extracted")

# Logging configuration
LOG_LEVEL = "INFO"  # DEBUG, INFO, WARNING, ERROR
LOG_RETENTION_DAYS = 30  # How long to keep log files

# ============================================================================
# CROSS-REFERENCE SETTINGS
# ============================================================================

# Reference pattern matching
PROVIDER_A_PATTERN = r'^(\d+)(?:-\d+)?$'  # Matches "6305005" or "6305005-00"
PROVIDER_B_PATTERN = r'^([A-Za-z]+)(\d+)$'  # Matches "ABC123456"

# Cross-reference confidence thresholds
CONFIDENCE_LEVELS = {
    "exact": 1.0,           # Perfect match
    "numeric_match": 0.9,    # Numeric parts match
    "partial": 0.7,          # Partial match
    "fuzzy": 0.5             # Fuzzy match
}

# ============================================================================
# LOW MOVEMENT TRACKING SETTINGS
# ============================================================================

# Thresholds for product movement tracking
STAGNANT_THRESHOLD_DAYS = 7      # Days without changes to consider stagnant
EXCLUSION_THRESHOLD_DAYS = 14    # Days to exclude from daily monitoring

# Categories for tracking
TRACKING_CATEGORIES = {
    "critical": {
        "stagnant_threshold": 3,      # Critical products become stagnant faster
        "exclusion_threshold": 7      # Exclude critical products sooner
    },
    "regular": {
        "stagnant_threshold": 7,      # Regular products standard threshold
        "exclusion_threshold": 14     # Standard exclusion threshold
    }
}

# ============================================================================
# REPORTING SETTINGS
# ============================================================================

# Report file naming
REPORT_PREFIX = "enhanced_report"
REPORT_DATE_FORMAT = "%Y-%m-%d"

# Report content options
INCLUDE_CROSS_REFERENCES = True
INCLUDE_LOW_MOVEMENT_ANALYSIS = True
INCLUDE_PROVIDER_COMPARISON = True
INCLUDE_CONFIDENCE_SCORES = True

# ============================================================================
# GUI SETTINGS
# ============================================================================

# GUI appearance
GUI_THEME = "dark"  # dark, light, system
GUI_WINDOW_SIZE = "1200x800"
GUI_REFRESH_RATE = 5000  # milliseconds

# Display options
SHOW_STATUS_COLORS = True
SHOW_CONFIDENCE_INDICATORS = True
SHOW_MOVEMENT_TRACKING = True
SHOW_CROSS_REFERENCE_MATCHES = True

# ============================================================================
# PERFORMANCE SETTINGS
# ============================================================================

# Processing options
BATCH_SIZE = 1000           # Process references in batches
MAX_WORKERS = 4             # Maximum concurrent workers
CACHE_SIZE = 10000          # Maximum items in memory cache

# Timeout settings
DOWNLOAD_TIMEOUT = 300      # seconds
PROCESSING_TIMEOUT = 600    # seconds
GUI_TIMEOUT = 30            # seconds

# ============================================================================
# BUSINESS LOGIC SETTINGS
# ============================================================================

# Product categorization
IMPORTANT_PRODUCT_THRESHOLD = 0.1  # Top 10% are "important"
CRITICAL_PRODUCT_THRESHOLD = 0.05  # Top 5% are "critical"

# Provider priority (for conflict resolution)
PROVIDER_PRIORITY = {
    "provider_a": 1,    # Higher priority (lower number)
    "provider_b": 2     # Lower priority
}

# ============================================================================
# NOTIFICATION SETTINGS
# ============================================================================

# Email notifications (if configured)
EMAIL_NOTIFICATIONS = False
EMAIL_RECIPIENTS = []
EMAIL_SMTP_SERVER = ""

# Alert thresholds
ALERT_CROSS_REFERENCE_CHANGES = True
ALERT_LOW_MOVEMENT_PRODUCTS = True
ALERT_SYSTEM_ERRORS = True

# ============================================================================
# ADVANCED SETTINGS
# ============================================================================

# Debug mode
DEBUG_MODE = False
VERBOSE_LOGGING = False

# Data validation
VALIDATE_REFERENCES = True
VALIDATE_DATES = True
VALIDATE_NUMERIC_VALUES = True

# Backup settings
CREATE_BACKUPS = True
BACKUP_RETENTION_DAYS = 7

# ============================================================================
# VALIDATION FUNCTIONS
# ============================================================================

def validate_config():
    """Validate configuration settings"""
    errors = []
    
    # Check paths
    if not os.path.exists(BASE_PATH):
        errors.append(f"Base path does not exist: {BASE_PATH}")
    
    # Check thresholds
    if STAGNANT_THRESHOLD_DAYS >= EXCLUSION_THRESHOLD_DAYS:
        errors.append("Stagnant threshold must be less than exclusion threshold")
    
    # Check batch sizes
    if BATCH_SIZE <= 0:
        errors.append("Batch size must be positive")
    
    # Check timeouts
    if any(timeout <= 0 for timeout in [DOWNLOAD_TIMEOUT, PROCESSING_TIMEOUT, GUI_TIMEOUT]):
        errors.append("All timeout values must be positive")
    
    return errors

def get_config_summary():
    """Get a summary of current configuration"""
    return {
        "base_path": BASE_PATH,
        "cross_reference_enabled": INCLUDE_CROSS_REFERENCES,
        "low_movement_tracking_enabled": INCLUDE_LOW_MOVEMENT_ANALYSIS,
        "gui_enabled": True,
        "stagnant_threshold_days": STAGNANT_THRESHOLD_DAYS,
        "exclusion_threshold_days": EXCLUSION_THRESHOLD_DAYS,
        "batch_size": BATCH_SIZE,
        "max_workers": MAX_WORKERS
    }

# Validate configuration on import
if __name__ == "__main__":
    errors = validate_config()
    if errors:
        print("Configuration errors found:")
        for error in errors:
            print(f"  ✗ {error}")
    else:
        print("✓ Configuration is valid")
        print("\nConfiguration Summary:")
        summary = get_config_summary()
        for key, value in summary.items():
            print(f"  {key}: {value}")
