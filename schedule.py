"""
Electric Vehicle Charging Station Scheduler

This script automates the scheduling of EV charging sessions using Selenium WebDriver
to interact with a charging station management system (STEVE). It reads charging schedules
from a JSON file and automatically starts/stops charging sessions at specified times.

Key Features:
- Automated login to charging station management system
- Schedule validation to prevent conflicts and errors
- Retry mechanism for failed operations
- Comprehensive logging
- Session management and recovery
- Overlap detection for charging sessions

Author: Hugo Chow
Date: [Date]
"""

"""
Electric Vehicle Charging Station Scheduler

This script automates the scheduling of EV charging sessions using Selenium WebDriver
to interact with a charging station management system (STEVE). It reads charging schedules
from a JSON file and automatically starts/stops charging sessions at specified times.

Key Features:
- Automated login to charging station management system
- Schedule validation to prevent conflicts and errors
- Retry mechanism for failed operations
- Comprehensive logging
- Session management and recovery
- Overlap detection for charging sessions
"""

import os
from selenium.common.exceptions import NoSuchElementException
import signal
import threading
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium import webdriver
from datetime import datetime
import json
import sys
import logging
import logging.handlers
import time

# =============================================================================
# CUSTOM EXCEPTION CLASSES
# =============================================================================


class ScheduleValidationError(Exception):
    """Raised when schedule validation fails."""
    pass


class WebDriverError(Exception):
    """Raised when WebDriver operations fail."""
    pass


class AuthenticationError(Exception):
    """Raised when login fails."""
    pass


class ConfigurationError(Exception):
    """Raised when configuration is invalid."""
    pass


class GracefulShutdown:
    """Handles graceful shutdown signals."""

    def __init__(self):
        self.shutdown_event = threading.Event()
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

    def _signal_handler(self, signum, frame):
        """Handle shutdown signals."""
        logging.info("Shutdown signal received. Cleaning up...")
        self.shutdown_event.set()

    def should_shutdown(self):
        """Check if shutdown has been requested."""
        return self.shutdown_event.is_set()


# =============================================================================
# CONFIGURATION SECTION
# =============================================================================


def load_config():
    """
    Load and validate configuration with defaults.

    Returns:
        Dict containing validated configuration

    Raises:
        ConfigurationError: If configuration is invalid
    """
    config_path = os.path.join(os.path.dirname(__file__), 'config.json')

    try:
        with open(config_path, 'r') as f:
            config = json.load(f)
    except FileNotFoundError:
        raise ConfigurationError(f"Config file not found: {config_path}")
    except json.JSONDecodeError as e:
        raise ConfigurationError(f"Invalid JSON in config file: {e}")

    # Validate required fields
    required_fields = ['STEVE_URL', 'USERNAME', 'PASSWORD', 'SCHEDULE_FILE']
    for field in required_fields:
        if field not in config:
            raise ConfigurationError(f"Missing required config field: {field}")

    # Set defaults for optional fields
    defaults = {
        'LOG_FILE': 'scheduler.log',
        'HEADLESS': True,
        'RETRY_ATTEMPTS': 3,
        'RETRY_DELAY': 5,
        'CHECK_INTERVAL': 30,
        'TRIGGER_WINDOW': 90,
        'HEALTH_CHECK_INTERVAL': 300,  # 5 minutes
        'HEALTH_CHECK_ENABLED': True,
        'HEALTH_CHECK_MAX_FAILURES': 5,
        'LOG_LEVEL': 'INFO',
        'LOG_MAX_SIZE': 10 * 1024 * 1024,  # 10MB
        'LOG_BACKUP_COUNT': 5,
        'SUPPRESS_URLLIB3_WARNINGS': True
    }

    for key, default_value in defaults.items():
        if key not in config:
            config[key] = default_value

    return config


# Custom exception for configuration errors
class ConfigurationError(Exception):
    """Raised when configuration is invalid."""
    pass


# Load configuration
try:
    CONFIG = load_config()
    STEVE_URL = CONFIG['STEVE_URL']
    USERNAME = CONFIG['USERNAME']
    PASSWORD = CONFIG['PASSWORD']
    SCHEDULE_FILE = CONFIG['SCHEDULE_FILE']
    LOG_FILE = os.path.join(os.path.dirname(__file__), CONFIG['LOG_FILE'])
    HEADLESS = CONFIG['HEADLESS']
    RETRY_ATTEMPTS = CONFIG['RETRY_ATTEMPTS']
    RETRY_DELAY = CONFIG['RETRY_DELAY']
    CHECK_INTERVAL = CONFIG['CHECK_INTERVAL']
    TRIGGER_WINDOW = CONFIG['TRIGGER_WINDOW']
    HEALTH_CHECK_INTERVAL = CONFIG['HEALTH_CHECK_INTERVAL']
    HEALTH_CHECK_ENABLED = CONFIG['HEALTH_CHECK_ENABLED']
    HEALTH_CHECK_MAX_FAILURES = CONFIG['HEALTH_CHECK_MAX_FAILURES']
    LOG_LEVEL = getattr(logging, CONFIG['LOG_LEVEL'].upper())
    LOG_MAX_SIZE = CONFIG['LOG_MAX_SIZE']
    LOG_BACKUP_COUNT = CONFIG['LOG_BACKUP_COUNT']
    SUPPRESS_URLLIB3_WARNINGS = CONFIG['SUPPRESS_URLLIB3_WARNINGS']
except ConfigurationError as e:
    print(f"Configuration error: {e}")
    sys.exit(1)


# =============================================================================
# LOGGING SETUP
# =============================================================================

def setup_logging():
    """Setup advanced logging with rotation and proper formatting."""

    # Create formatter
    formatter = logging.Formatter(
        '[%(asctime)s] %(levelname)s: %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    # Create rotating file handler
    file_handler = logging.handlers.RotatingFileHandler(
        LOG_FILE,
        maxBytes=LOG_MAX_SIZE,
        backupCount=LOG_BACKUP_COUNT,
        encoding='utf-8'
    )
    file_handler.setFormatter(formatter)
    file_handler.setLevel(LOG_LEVEL)

    # Create console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    console_handler.setLevel(LOG_LEVEL)

    # Setup root logger
    logger = logging.getLogger()
    logger.setLevel(LOG_LEVEL)

    # Remove existing handlers to avoid duplicates
    for handler in logger.handlers[:]:
        logger.removeHandler(handler)

    # Add our handlers
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    # Log initial setup
    logging.info("📝 Logging system initialized")
    logging.info(f"📁 Log file: {LOG_FILE}")
    logging.info(f"📊 Log level: {CONFIG['LOG_LEVEL']}")
    logging.info(
        f"🔄 Log rotation: {LOG_MAX_SIZE / (1024*1024):.1f}MB max, {LOG_BACKUP_COUNT} backups")


# Initialize logging
setup_logging()

# Suppress urllib3 warnings if configured
if SUPPRESS_URLLIB3_WARNINGS:
    import urllib3
    import warnings
    # Disable all urllib3 warnings
    urllib3.disable_warnings()
    # Suppress specific connection warnings
    warnings.filterwarnings(
        "ignore", message=".*Failed to establish a new connection.*")
    warnings.filterwarnings("ignore", message=".*Connection refused.*")
    warnings.filterwarnings("ignore", message=".*Retrying.*")
    warnings.filterwarnings("ignore", message=".*NewConnectionError.*")
    warnings.filterwarnings("ignore", message=".*MaxRetryError.*")
    # Set urllib3 logger to ERROR level
    logging.getLogger("urllib3").setLevel(logging.ERROR)
    logging.getLogger("urllib3.connectionpool").setLevel(logging.ERROR)
    logging.getLogger("urllib3.util.retry").setLevel(logging.ERROR)

# =============================================================================
# SELENIUM WEBDRIVER SETUP
# =============================================================================

# Configure Chrome WebDriver options
options = Options()
if HEADLESS:
    options.add_argument("--headless")  # Run browser without GUI
options.add_argument("--no-sandbox")    # Disable sandbox for stability
options.add_argument("--disable-dev-shm-usage")  # Disable shared memory usage
driver = None  # Global driver instance (initialized in safe_run)

# Global shutdown handler
shutdown_handler = GracefulShutdown()

# Global health check tracking
last_health_check = time.time()
health_check_failures = 0

# Global metrics tracking


class Metrics:
    """Tracks operational metrics and performance data."""

    def __init__(self):
        self.operations_started = 0
        self.operations_stopped = 0
        self.failed_operations = 0
        self.retry_attempts = 0
        self.health_check_failures = 0
        self.last_operation_time = None
        self.start_time = time.time()
        self.operation_times = []  # Track operation durations
        self.slow_operations = 0   # Operations taking > 12 seconds
        self.session_durations = []  # Track charging session durations
        self.error_counts = {}     # Track different types of errors

    def record_operation(self, operation_type, success, duration=None):
        """Record an operation attempt."""
        if operation_type == "start":
            self.operations_started += 1
        elif operation_type == "stop":
            self.operations_stopped += 1

        if not success:
            self.failed_operations += 1

        if duration:
            self.operation_times.append(duration)
            if duration > 12.0:
                self.slow_operations += 1

        self.last_operation_time = time.time()

    def record_retry(self):
        """Record a retry attempt."""
        self.retry_attempts += 1

    def record_error(self, error_type):
        """Record an error occurrence."""
        self.error_counts[error_type] = self.error_counts.get(
            error_type, 0) + 1

    def record_session_duration(self, duration):
        """Record a charging session duration."""
        self.session_durations.append(duration)

    def get_summary(self):
        """Get comprehensive metrics summary."""
        total_operations = self.operations_started + self.operations_stopped
        success_rate = 0.0
        avg_operation_time = 0.0
        avg_session_duration = 0.0

        if total_operations > 0:
            successful = total_operations - self.failed_operations
            success_rate = (successful / total_operations) * 100

        if self.operation_times:
            avg_operation_time = sum(
                self.operation_times) / len(self.operation_times)

        if self.session_durations:
            avg_session_duration = sum(
                self.session_durations) / len(self.session_durations)

        return {
            'operations_started': self.operations_started,
            'operations_stopped': self.operations_stopped,
            'failed_operations': self.failed_operations,
            'success_rate': success_rate,
            'retry_attempts': self.retry_attempts,
            'health_check_failures': self.health_check_failures,
            'slow_operations': self.slow_operations,
            'avg_operation_time': avg_operation_time,
            'avg_session_duration': avg_session_duration,
            'total_runtime': time.time() - self.start_time,
            'last_operation_time': self.last_operation_time,
            'error_counts': self.error_counts.copy(),
            'uptime_hours': (time.time() - self.start_time) / 3600
        }

    def reset(self):
        """Reset all metrics (useful for daily resets)."""
        self.operations_started = 0
        self.operations_stopped = 0
        self.failed_operations = 0
        self.retry_attempts = 0
        self.health_check_failures = 0
        self.operation_times = []
        self.slow_operations = 0
        self.session_durations = []
        self.error_counts = {}


# Initialize global metrics
metrics = Metrics()


# =============================================================================
# HEALTH CHECK FUNCTIONS
# =============================================================================

def health_check():
    """
    Perform system health check.

    Returns:
        bool: True if system is healthy, False otherwise
    """
    global health_check_failures

    try:
        if driver is None:
            logging.warning("Health check failed: WebDriver not initialized")
            health_check_failures += 1
            metrics.health_check_failures = health_check_failures
            metrics.record_error("WebDriverNotInitialized")
            return False

        # Check if WebDriver is responsive
        current_url = driver.current_url

        # Check if still logged in
        ensure_logged_in()

        # Reset failure count on successful health check
        if health_check_failures > 0:
            logging.info(
                f"✅ Health check passed after {health_check_failures} failures")
            health_check_failures = 0
            metrics.health_check_failures = health_check_failures

        logging.debug("Health check passed")
        return True

    except Exception as e:
        health_check_failures += 1
        metrics.health_check_failures = health_check_failures
        metrics.record_error("HealthCheckFailed")
        logging.warning(
            f"Health check failed (attempt {health_check_failures}): {e}")
        return False


def perform_health_check():
    """
    Perform health check if enough time has passed since last check.
    """
    global last_health_check

    # Skip health checks if disabled
    if not HEALTH_CHECK_ENABLED:
        return

    current_time = time.time()
    if current_time - last_health_check >= HEALTH_CHECK_INTERVAL:
        if health_check():
            last_health_check = current_time
        else:
            # If health check fails, try to recover
            attempt_recovery()


def attempt_recovery():
    """
    Attempt to recover from health check failures.
    """
    global health_check_failures

    if health_check_failures >= 3:
        logging.error(
            f"Health check failed {health_check_failures} times. Attempting recovery...")

        try:
            # Try to re-authenticate
            ensure_logged_in()
            logging.info("✅ Recovery successful - re-authenticated")
            health_check_failures = 0
        except Exception as e:
            logging.error(f"Recovery failed: {e}")
            # If recovery fails too many times, trigger shutdown
            if health_check_failures >= HEALTH_CHECK_MAX_FAILURES:
                logging.critical(
                    f"Too many health check failures ({health_check_failures}). Triggering shutdown.")
                shutdown_handler.shutdown_event.set()


def log_health_status():
    """
    Log current health status for monitoring.
    """
    global health_check_failures, last_health_check

    status = "HEALTHY" if health_check_failures == 0 else f"UNHEALTHY ({health_check_failures} failures)"
    time_since_check = time.time() - last_health_check

    logging.info(
        f"🏥 Health Status: {status} | Last check: {time_since_check:.0f}s ago")

    if health_check_failures > 0:
        logging.warning(
            f"⚠️  System has {health_check_failures} consecutive health check failures")


def log_metrics_summary():
    """
    Log comprehensive metrics summary for monitoring.
    """
    summary = metrics.get_summary()

    logging.info("📊 Metrics Summary:")
    logging.info(
        f"  🔄 Operations: {summary['operations_started']} started, {summary['operations_stopped']} stopped")
    logging.info(f"  ✅ Success Rate: {summary['success_rate']:.1f}%")
    logging.info(f"  ❌ Failed Operations: {summary['failed_operations']}")
    logging.info(f"  🔁 Retry Attempts: {summary['retry_attempts']}")
    logging.info(f"  🐌 Slow Operations: {summary['slow_operations']}")
    logging.info(
        f"  ⏱️  Avg Operation Time: {summary['avg_operation_time']:.2f}s")
    logging.info(
        f"  ⏰ Avg Session Duration: {summary['avg_session_duration']:.2f}s")
    logging.info(
        f"  🏥 Health Check Failures: {summary['health_check_failures']}")
    logging.info(f"  ⏱️  Uptime: {summary['uptime_hours']:.1f} hours")

    if summary['last_operation_time']:
        time_since_last = time.time() - summary['last_operation_time']
        logging.info(f"  🕐 Last Operation: {time_since_last:.0f}s ago")

    # Log error breakdown if any errors occurred
    if summary['error_counts']:
        logging.info("  🚨 Error Breakdown:")
        for error_type, count in summary['error_counts'].items():
            logging.info(f"    - {error_type}: {count} occurrences")


def log_system_stats():
    """
    Log system statistics and performance metrics.
    """
    import psutil
    import os

    try:
        # Get process information
        process = psutil.Process(os.getpid())
        memory_info = process.memory_info()
        cpu_percent = process.cpu_percent()

        # Get system information
        system_memory = psutil.virtual_memory()

        # Calculate log file size
        log_size = 0
        if os.path.exists(LOG_FILE):
            log_size = os.path.getsize(LOG_FILE)

        # Log statistics
        logging.info("📊 System Statistics:")
        logging.info(
            f"  💾 Memory Usage: {memory_info.rss / (1024*1024):.1f}MB (Process) | {system_memory.percent:.1f}% (System)")
        logging.info(f"  🖥️  CPU Usage: {cpu_percent:.1f}%")
        logging.info(f"  📁 Log File Size: {log_size / (1024*1024):.2f}MB")
        logging.info(
            f"  ⏱️  Uptime: {time.time() - process.create_time():.0f}s")

    except ImportError:
        logging.warning("📊 psutil not available - system statistics disabled")
    except Exception as e:
        logging.warning(f"📊 Failed to get system statistics: {e}")


def log_performance_metrics(operation_name, start_time, success=True):
    """
    Log performance metrics for operations.

    Args:
        operation_name (str): Name of the operation
        start_time (float): Start time of the operation
        success (bool): Whether the operation was successful
    """
    duration = time.time() - start_time
    status = "✅" if success else "❌"

    logging.info(f"{status} {operation_name} completed in {duration:.2f}s")

    # Log slow operations
    if duration > 12.0:
        logging.warning(
            f"🐌 Slow operation detected: {operation_name} took {duration:.2f}s")


def archive_old_logs():
    """
    Archive old log files to prevent disk space issues.
    """
    import glob
    from datetime import datetime, timedelta

    try:
        # Get log directory
        log_dir = os.path.dirname(LOG_FILE)
        if not log_dir:
            log_dir = "."

        # Find old log files (older than 30 days)
        cutoff_date = datetime.now() - timedelta(days=30)
        old_logs = []

        for log_file in glob.glob(os.path.join(log_dir, "*.log*")):
            if os.path.getctime(log_file) < cutoff_date.timestamp():
                old_logs.append(log_file)

        if old_logs:
            logging.info(f"🗂️  Found {len(old_logs)} old log files to archive")

            # Create archive directory
            archive_dir = os.path.join(log_dir, "archive")
            os.makedirs(archive_dir, exist_ok=True)

            # Move old files to archive
            for log_file in old_logs:
                filename = os.path.basename(log_file)
                archive_path = os.path.join(archive_dir, filename)
                os.rename(log_file, archive_path)
                logging.info(f"📦 Archived: {filename}")
        else:
            logging.debug("🗂️  No old log files found for archiving")

    except Exception as e:
        logging.warning(f"🗂️  Failed to archive old logs: {e}")


def cleanup_old_archives():
    """
    Clean up very old archived logs (older than 90 days).
    """
    import glob
    from datetime import datetime, timedelta

    try:
        # Get archive directory
        log_dir = os.path.dirname(LOG_FILE)
        if not log_dir:
            log_dir = "."
        archive_dir = os.path.join(log_dir, "archive")

        if not os.path.exists(archive_dir):
            return

        # Find very old archived files (older than 90 days)
        cutoff_date = datetime.now() - timedelta(days=90)
        old_archives = []

        for archive_file in glob.glob(os.path.join(archive_dir, "*")):
            if os.path.getctime(archive_file) < cutoff_date.timestamp():
                old_archives.append(archive_file)

        if old_archives:
            logging.info(
                f"🗑️  Found {len(old_archives)} old archived files to clean up")

            for archive_file in old_archives:
                filename = os.path.basename(archive_file)
                os.remove(archive_file)
                logging.info(f"📦 Deleted old archive: {filename}")
        else:
            logging.debug("🗑️  No old archived files found for cleanup")

    except Exception as e:
        logging.warning(f"🗑️  Failed to cleanup old archives: {e}")


def export_metrics_to_json():
    """
    Export current metrics to JSON file for external monitoring.
    """
    try:
        metrics_file = os.path.join(os.path.dirname(LOG_FILE), "metrics.json")
        summary = metrics.get_summary()

        # Add timestamp
        summary['timestamp'] = datetime.now().isoformat()
        summary['timestamp_unix'] = time.time()

        # Write to file
        with open(metrics_file, 'w') as f:
            json.dump(summary, f, indent=2)

        logging.debug(f"📊 Metrics exported to {metrics_file}")

    except Exception as e:
        logging.warning(f"📊 Failed to export metrics: {e}")


def reset_daily_metrics():
    """
    Reset metrics for daily tracking (called at midnight).
    """
    logging.info("🔄 Resetting daily metrics")
    metrics.reset()
    logging.info("✅ Daily metrics reset complete")


def login(username, password):
    """
    Authenticate with the charging station management system.

    Args:
        username (str): Login username
        password (str): Login password

    Raises:
        AuthenticationError: If login fails
    """
    try:
        # Navigate to login page
        driver.get(f"{STEVE_URL}/signin")

        # Fill in login credentials
        driver.find_element(By.NAME, "username").send_keys(username)
        driver.find_element(By.NAME, "password").send_keys(password)

        # Submit login form
        driver.find_element(By.XPATH, "//input[@type='submit']").click()
        time.sleep(1)  # Wait for page to load

        # Verify login was successful
        if "signin" in driver.current_url:
            raise AuthenticationError("Login failed - still on signin page")

    except Exception as e:
        raise AuthenticationError(f"Login failed: {e}")


def ensure_logged_in():
    """
    Check if user is still logged in and re-authenticate if session expired.

    Raises:
        AuthenticationError: If re-authentication fails
    """
    try:
        driver.get(f"{STEVE_URL}/home")
        time.sleep(1)

        # If redirected to signin page, session has expired
        if "signin" in driver.current_url:
            logging.info("🔐 Session expired. Logging in again...")
            login(USERNAME, PASSWORD)
    except Exception as e:
        raise AuthenticationError(f"Failed to ensure login: {e}")


def validate_schedule(schedule):
    """
    Comprehensive validation of the charging schedule to ensure data integrity.

    Validates:
    - Required fields are present
    - No duplicate schedule IDs
    - Valid connector IDs (numeric)
    - Valid time formats
    - Start time is before stop time
    - No overlapping schedules for same charge box/connector

    Args:
        schedule (list): List of schedule dictionaries

    Raises:
        SystemExit: If validation fails
    """
    from collections import defaultdict

    # Required fields for each schedule entry
    required_keys = {"schedule_id", "charge_box_id",
                     "connector_id", "id_tag", "start_time", "stop_time"}
    errors = []
    seen_ids = set()  # Track seen schedule IDs to detect duplicates
    # Group schedules by charge box + connector
    schedule_by_box_connector = defaultdict(list)

    # Validate each schedule entry
    for i, entry in enumerate(schedule):
        entry_label = f"Entry {i+1} (schedule_id: {entry.get('schedule_id', 'N/A')})"

        # Check for missing required fields
        missing = required_keys - entry.keys()
        if missing:
            errors.append(
                f"{entry_label} is missing keys: {', '.join(missing)}")
            continue

        # Check for duplicate schedule IDs
        schedule_id = entry["schedule_id"]
        if schedule_id in seen_ids:
            errors.append(
                f"{entry_label} has duplicate schedule_id: {schedule_id}")
        else:
            seen_ids.add(schedule_id)

        # Validate connector ID is numeric
        if not str(entry["connector_id"]).isdigit():
            errors.append(
                f"{entry_label} has invalid connector_id: {entry['connector_id']}")

        # Validate time format and logic
        try:
            start_dt = datetime.strptime(entry["start_time"], "%H:%M")
            stop_dt = datetime.strptime(entry["stop_time"], "%H:%M")
        except ValueError:
            errors.append(f"{entry_label} has invalid time format.")
            continue

        # Ensure stop time is after start time
        if stop_dt <= start_dt:
            errors.append(f"{entry_label} stop_time must be after start_time.")
            continue

        # Group schedules by charge box and connector for overlap detection
        key = (entry["charge_box_id"], str(entry["connector_id"]))
        schedule_by_box_connector[key].append(
            (start_dt, stop_dt, schedule_id, entry_label))

    # Detect overlapping schedules for the same charge box and connector
    for (cbid, cid), slots in schedule_by_box_connector.items():
        sorted_slots = sorted(slots, key=lambda x: x[0])  # Sort by start time
        for i in range(len(sorted_slots) - 1):
            curr_end = sorted_slots[i][1]
            next_start = sorted_slots[i + 1][0]
            if curr_end > next_start:
                err_msg = (f"⚠️ Overlapping schedule for charge_box_id={cbid}, connector_id={cid}: "
                           f"{sorted_slots[i][3]} and {sorted_slots[i + 1][3]}")
                errors.append(err_msg)

    # Report validation results
    if errors:
        error_msg = "Schedule JSON validation failed:\n" + \
            "\n".join(f"  - {err}" for err in errors)
        raise ScheduleValidationError(error_msg)
    else:
        logging.info("✅ Schedule JSON validation passed.")


def select_option(select_element, target_value, name_for_log):
    """
    Select an option from a dropdown/select element by its accessible name.

    Args:
        select_element: Selenium WebElement representing the select element
        target_value (str): The value to select
        name_for_log (str): Name for logging purposes

    Raises:
        WebDriverError: If target value is not found in options
    """
    try:
        options = select_element.find_elements(By.TAG_NAME, "option")
        for option in options:
            if option.accessible_name == target_value:
                option.click()
                return
        raise WebDriverError(
            f"'{target_value}' not found in {name_for_log} options.")
    except Exception as e:
        raise WebDriverError(f"Failed to select option '{target_value}': {e}")


def wait_for_response_result(operation_name):
    """
    Wait for and check the result of an operation from the web interface.

    Args:
        operation_name (str): Name of the operation for logging

    Returns:
        bool: True if operation was accepted

    Raises:
        WebDriverError: If operation was rejected or timeout occurred
    """
    logging.info(f"⏳ Waiting for '{operation_name}' result...")
    response_text = ""

    # Poll for result up to 15 seconds
    for _ in range(15):
        try:
            result_table = driver.find_element(By.CSS_SELECTOR, "table.res")
            response_cell = result_table.find_element(
                By.XPATH, ".//tbody/tr/td[2]")
            response_text = response_cell.text.strip()
            if response_text in ["Accepted", "Rejected"]:
                break
        except NoSuchElementException:
            pass
        time.sleep(1)

    # Handle response
    if response_text == "Accepted":
        logging.info(f"✅ {operation_name} was accepted.")
        return True
    elif response_text == "Rejected":
        raise WebDriverError(f"{operation_name} was rejected.")
    else:
        raise WebDriverError(
            f"{operation_name} response not received within timeout.")


def retry_operation(operation_fn, *args, retries=None, delay=None):
    """
    Execute an operation with automatic retry on failure.

    Args:
        operation_fn: Function to execute
        *args: Arguments to pass to the function
        retries (int): Number of retry attempts (uses config default if None)
        delay (int): Delay between retries in seconds (uses config default if None)

    Returns:
        bool: True if operation succeeded, False if all attempts failed
    """
    if retries is None:
        retries = RETRY_ATTEMPTS
    if delay is None:
        delay = RETRY_DELAY
    for attempt in range(1, retries + 1):
        try:
            result = operation_fn(*args)
            # Record successful operation
            if attempt > 1:
                metrics.record_retry()
            return result
        except Exception as e:
            logging.error(f"Attempt {attempt} failed: {e}")
            metrics.record_error(type(e).__name__)

            if attempt < retries:
                logging.info(f"Retrying in {delay} seconds...")
                metrics.record_retry()
                time.sleep(delay)
            else:
                logging.error("❌ All attempts failed.")
                return False


def start(charge_box_id, id_tag, connector_id):
    """
    Start a charging session for the specified parameters.

    Args:
        charge_box_id (str): ID of the charge box
        id_tag (str): User/vehicle ID tag
        connector_id (str): Connector ID to use

    Returns:
        bool: True if operation was successful

    Raises:
        WebDriverError: If operation fails
    """
    start_time = time.time()

    try:
        ensure_logged_in()

        # Navigate to remote start operation page
        driver.get(f"{STEVE_URL}/operations/v1.6/RemoteStartTransaction")

        # Select charge box
        select_option(driver.find_element(
            By.NAME, "chargePointSelectList"), charge_box_id, "Charge Box ID")
        time.sleep(1)

        # Select connector
        select_option(driver.find_element(By.NAME, "connectorId"),
                      connector_id, "Connector ID")

        # Select ID tag
        select_option(driver.find_element(By.NAME, "idTag"), id_tag, "ID Tag")
        time.sleep(1)

        # Submit the start request
        driver.find_element(By.XPATH, "//input[@type='submit']").click()
        result = wait_for_response_result("Remote Start")
        duration = time.time() - start_time
        log_performance_metrics("Start Operation", start_time, result)
        metrics.record_operation("start", result, duration)
        return result
    except Exception as e:
        duration = time.time() - start_time
        log_performance_metrics("Start Operation", start_time, False)
        metrics.record_operation("start", False, duration)
        metrics.record_error("StartOperationFailed")
        raise WebDriverError(f"Start operation failed: {e}")


def stop(charge_box_id):
    """
    Stop the active charging session for the specified charge box.

    Args:
        charge_box_id (str): ID of the charge box

    Returns:
        bool: True if operation was successful

    Raises:
        WebDriverError: If no active transaction is found or operation fails
    """
    start_time = time.time()

    try:
        ensure_logged_in()

        # Navigate to remote stop operation page
        driver.get(f"{STEVE_URL}/operations/v1.6/RemoteStopTransaction")

        # Select charge box
        select_option(driver.find_element(
            By.NAME, "chargePointSelectList"), charge_box_id, "Charge Box ID")
        time.sleep(1)

        # Select the first available transaction (most recent)
        sel_id = driver.find_element(By.NAME, "transactionId")
        id_options = sel_id.find_elements(By.TAG_NAME, "option")
        if not id_options:
            raise WebDriverError("No active transaction found to stop.")
        id_options[0].click()
        time.sleep(1)

        # Submit the stop request
        driver.find_element(By.XPATH, "//input[@type='submit']").click()
        result = wait_for_response_result("Remote Stop")
        duration = time.time() - start_time
        log_performance_metrics("Stop Operation", start_time, result)
        metrics.record_operation("stop", result, duration)
        return result
    except Exception as e:
        duration = time.time() - start_time
        log_performance_metrics("Stop Operation", start_time, False)
        metrics.record_operation("stop", False, duration)
        metrics.record_error("StopOperationFailed")
        raise WebDriverError(f"Stop operation failed: {e}")


def should_trigger(scheduled_str, triggered_key, triggered_set, window_seconds=None):
    """
    Determine if a scheduled operation should be triggered based on timing.

    Args:
        scheduled_str (str): Scheduled time in "YYYY-MM-DD HH:MM:SS" format
        triggered_key (str): Unique key for this operation
        triggered_set (set): Set of already triggered operations
        window_seconds (int): Time window in seconds to trigger the operation (uses config default if None)

    Returns:
        bool: True if operation should be triggered
    """
    if window_seconds is None:
        window_seconds = TRIGGER_WINDOW
    # Don't trigger if already triggered
    if triggered_key in triggered_set:
        return False

    # Parse scheduled time
    try:
        scheduled_time = datetime.strptime(scheduled_str, "%Y-%m-%d %H:%M:%S")
    except ValueError as e:
        logging.error(f"Invalid datetime format: {scheduled_str} ({e})")
        metrics.record_error("InvalidDateTimeFormat")
        return False

    # Check if current time is within trigger window
    now = datetime.now()
    delta = (now - scheduled_time).total_seconds()
    return 0 <= delta <= window_seconds


def calculate_session_duration(start_time_str, stop_time_str):
    """
    Calculate the duration of a charging session.

    Args:
        start_time_str (str): Start time string
        stop_time_str (str): Stop time string

    Returns:
        float: Duration in seconds
    """
    try:
        start_time = datetime.strptime(start_time_str, "%Y-%m-%d %H:%M:%S")
        stop_time = datetime.strptime(stop_time_str, "%Y-%m-%d %H:%M:%S")
        duration = (stop_time - start_time).total_seconds()
        return duration
    except ValueError as e:
        logging.error(f"Failed to calculate session duration: {e}")
        return 0.0


def visualize_schedule(schedule):
    """
    Display the current day's schedule in a readable format.

    Args:
        schedule (list): List of schedule dictionaries
    """
    logging.info("📅 Today's Schedule:")
    today = datetime.now().strftime("%Y-%m-%d")
    for entry in schedule:
        logging.info(
            f" - {entry['schedule_id']} | {entry['charge_box_id']} | {entry['id_tag']} | {entry['start_time']} ➜ {entry['stop_time']}")


def run_schedule():
    """
    Main scheduling loop that continuously monitors and executes charging schedules.

    This function:
    1. Loads and validates the schedule
    2. Runs an infinite loop checking for scheduled operations
    3. Triggers start/stop operations at appropriate times
    4. Resets triggered operations daily
    """
    try:
        # Load schedule from JSON file
        SCHEDULE_FILE = os.path.join(
            os.path.dirname(__file__), CONFIG['SCHEDULE_FILE'])
        with open(SCHEDULE_FILE, "r") as f:
            schedule = json.load(f)

        # Validate schedule and display it
        validate_schedule(schedule)
        visualize_schedule(schedule)

        # Track which operations have been triggered to avoid duplicates
        triggered = set()
        last_day = datetime.now().day
        last_health_log = time.time()
        last_stats_log = time.time()
        last_maintenance_log = time.time()
        last_metrics_log = time.time()

        # Main scheduling loop
        while not shutdown_handler.should_shutdown():
            now = datetime.now()
            today_str = now.strftime("%Y-%m-%d")

            # Reset triggered operations at the start of a new day
            if now.day != last_day:
                triggered.clear()
                last_day = now.day
                logging.info("🔁 New day: Resetting triggered set.")
                reset_daily_metrics()  # Reset daily metrics

            # Perform periodic health check
            perform_health_check()

            # Log health status periodically (every hour)
            current_time = time.time()
            if current_time - last_health_log >= 3600:  # 1 hour
                log_health_status()
                last_health_log = current_time

            # Log system statistics periodically (every 2 hours)
            if current_time - last_stats_log >= 7200:  # 2 hours
                log_system_stats()
                last_stats_log = current_time

            # Perform log maintenance periodically (every 6 hours)
            if current_time - last_maintenance_log >= 21600:  # 6 hours
                archive_old_logs()
                cleanup_old_archives()
                last_maintenance_log = current_time

            # Log metrics summary periodically (every 4 hours)
            if current_time - last_metrics_log >= 14400:  # 4 hours
                log_metrics_summary()
                export_metrics_to_json()  # Export for external monitoring
                last_metrics_log = current_time

            # Check each schedule entry for operations to trigger
            for entry in schedule:
                if shutdown_handler.should_shutdown():
                    break

                cbid = entry["charge_box_id"]
                cid = entry["connector_id"]
                tag = entry["id_tag"]
                sched_id = entry["schedule_id"]

                # Create full datetime strings for start and stop times
                start_time_str = f"{today_str} {entry['start_time']}:00"
                stop_time_str = f"{today_str} {entry['stop_time']}:00"

                # Create unique keys for start and stop operations
                key_start = f"{sched_id}_start"
                key_stop = f"{sched_id}_stop"

                # Check if start operation should be triggered
                if should_trigger(start_time_str, key_start, triggered):
                    logging.info(
                        f"⏰ {sched_id} START⚡️ triggered: {cbid} | {tag}")
                    if retry_operation(start, cbid, tag, cid):
                        triggered.add(key_start)

                # Check if stop operation should be triggered
                if should_trigger(stop_time_str, key_stop, triggered):
                    logging.info(
                        f"⏰ {sched_id} STOP⛔️ triggered: {cbid} | {tag}")
                    if retry_operation(stop, cbid):
                        triggered.add(key_stop)
                        # Calculate and record session duration
                        duration = calculate_session_duration(
                            start_time_str, stop_time_str)
                        if duration > 0:
                            metrics.record_session_duration(duration)

            # Wait before next check (with shutdown check)
            for _ in range(CHECK_INTERVAL):
                if shutdown_handler.should_shutdown():
                    break
                time.sleep(1)

    except Exception as e:
        logging.error(f"Error in scheduling loop: {e}")
        raise


# =============================================================================
# MAIN EXECUTION SECTION
# =============================================================================

def cleanup():
    """Perform cleanup operations before shutdown."""
    logging.info("🧹 Performing cleanup...")

    # Close WebDriver
    global driver
    if driver:
        try:
            # Try to close the browser gracefully
            driver.quit()
            logging.info("🔌 WebDriver closed successfully")
        except Exception as e:
            # Check if it's a connection error (browser already closed)
            error_str = str(e)
            if any(phrase in error_str for phrase in [
                "Connection refused",
                "Failed to establish a new connection",
                "NewConnectionError",
                "MaxRetryError"
            ]):
                logging.info("🔌 WebDriver already closed (connection refused)")
            else:
                logging.warning(f"Failed to close WebDriver: {e}")
        finally:
            driver = None


def safe_run():
    """
    Main execution function with proper error handling and cleanup.

    This function:
    1. Initializes the WebDriver
    2. Performs initial login
    3. Runs the scheduling loop
    4. Ensures proper cleanup on exit
    """
    try:
        global driver
        # Initialize Chrome WebDriver with configured options
        options = Options()
        if HEADLESS:
            options.add_argument("--headless")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-gpu")
        options.add_argument("--window-size=1920,1080")
        options.add_argument("--remote-debugging-port=0")  # Use random port
        options.add_argument("--disable-extensions")
        options.add_argument("--disable-plugins")

        driver = webdriver.Chrome(options=options)
        driver.implicitly_wait(10)  # Wait up to 10 seconds for elements
        logging.info("🚀 WebDriver initialized successfully")

        # Perform initial login
        login(USERNAME, PASSWORD)
        logging.info("🔐 Login successful")

        # Start the main scheduling loop
        run_schedule()

    except AuthenticationError as e:
        logging.critical(f"💥 Authentication failed: {e}")
    except WebDriverError as e:
        logging.critical(f"💥 WebDriver error: {e}")
    except ScheduleValidationError as e:
        logging.critical(f"💥 Schedule validation error: {e}")
    except Exception as e:
        logging.critical(f"💥 Unhandled exception occurred: {e}", exc_info=True)
    finally:
        cleanup()


# Top-level resilience loop for automatic restart on failures
if __name__ == "__main__":
    logging.info("🚀 Starting EV Charging Station Scheduler")

    try:
        while not shutdown_handler.should_shutdown():
            try:
                safe_run()
            except KeyboardInterrupt:
                logging.info("🛑 Shutdown requested by user. Exiting.")
                break
            except Exception as e:
                logging.error(f"🚨 Top-level exception: {e}", exc_info=True)

            if not shutdown_handler.should_shutdown():
                logging.info("🔁 Restarting in 10 seconds...")
                time.sleep(10)
    finally:
        cleanup()
        logging.info("👋 Scheduler shutdown complete")
