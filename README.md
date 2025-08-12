# EV Charging Station Scheduler

Automated scheduling system for electric vehicle charging stations using Selenium WebDriver.

## Features

- **Automated Login**: Authenticates with charging station management system
- **Schedule Validation**: Comprehensive validation to prevent conflicts and errors
- **Retry Mechanism**: Automatic retry for failed operations
- **Comprehensive Logging**: Logs to both file and console
- **Session Management**: Automatic session recovery
- **Overlap Detection**: Prevents overlapping charging sessions
- **Configuration Management**: Robust configuration with validation and defaults
- **Graceful Shutdown**: Proper signal handling and resource cleanup
- **Health Monitoring**: Automatic health checks and recovery mechanisms
- **Advanced Logging**: Rotating log files, performance metrics, and system statistics
- **Metrics & Monitoring**: Comprehensive operational metrics and performance tracking

## Setup

1. Install dependencies:

   ```bash
   pip install selenium
   pip install psutil  # Optional: for system statistics
   ```

2. Configure `config.json` with your settings (see Configuration section below)

3. Create `schedule.json` with your charging schedule (see Schedule Format section below)

4. Run the scheduler:
   ```bash
   python schedule.py
   ```

## Configuration

The system uses a `config.json` file for all configuration. Here's the complete configuration structure:

### Required Fields

| Field           | Description                                         | Example                           |
| --------------- | --------------------------------------------------- | --------------------------------- |
| `STEVE_URL`     | Base URL for the charging station management system | `"https://your-steve-system.com"` |
| `USERNAME`      | Login username                                      | `"your_username"`                 |
| `PASSWORD`      | Login password                                      | `"your_password"`                 |
| `SCHEDULE_FILE` | Path to the schedule JSON file                      | `"schedule.json"`                 |

### Optional Fields (with defaults)

| Field                       | Description                                    | Default           | Example                |
| --------------------------- | ---------------------------------------------- | ----------------- | ---------------------- |
| `LOG_FILE`                  | Log file path                                  | `"scheduler.log"` | `"logs/scheduler.log"` |
| `HEADLESS`                  | Run browser without GUI                        | `true`            | `false`                |
| `RETRY_ATTEMPTS`            | Number of retry attempts for failed operations | `3`               | `5`                    |
| `RETRY_DELAY`               | Delay between retries in seconds               | `5`               | `10`                   |
| `CHECK_INTERVAL`            | Interval between schedule checks in seconds    | `30`              | `60`                   |
| `TRIGGER_WINDOW`            | Time window to trigger operations in seconds   | `90`              | `120`                  |
| `HEALTH_CHECK_INTERVAL`     | Health check interval in seconds               | `300`             | `600`                  |
| `HEALTH_CHECK_ENABLED`      | Enable/disable health monitoring               | `true`            | `false`                |
| `HEALTH_CHECK_MAX_FAILURES` | Maximum consecutive failures before shutdown   | `5`               | `10`                   |
| `LOG_LEVEL`                 | Logging level                                  | `"INFO"`          | `"DEBUG"`              |
| `LOG_MAX_SIZE`              | Maximum log file size in bytes                 | `10485760` (10MB) | `20971520`             |
| `LOG_BACKUP_COUNT`          | Number of backup log files                     | `5`               | `10`                   |
| `SUPPRESS_URLLIB3_WARNINGS` | Suppress urllib3 connection warnings           | `true`            | `false`                |

### Example Configuration

```json
{
  "STEVE_URL": "https://your-steve-system.com",
  "USERNAME": "your_username",
  "PASSWORD": "your_password",
  "SCHEDULE_FILE": "schedule.json",
  "LOG_FILE": "scheduler.log",
  "HEADLESS": true,
  "RETRY_ATTEMPTS": 3,
  "RETRY_DELAY": 5,
  "CHECK_INTERVAL": 30,
  "TRIGGER_WINDOW": 90,
  "HEALTH_CHECK_INTERVAL": 300,
  "HEALTH_CHECK_ENABLED": true,
  "HEALTH_CHECK_MAX_FAILURES": 5,
  "LOG_LEVEL": "INFO",
  "LOG_MAX_SIZE": 10485760,
  "LOG_BACKUP_COUNT": 5,
  "SUPPRESS_URLLIB3_WARNINGS": true
}
```

## Schedule Format

Each entry in `schedule.json` should contain the following fields:

| Field           | Description                        | Example       |
| --------------- | ---------------------------------- | ------------- |
| `schedule_id`   | Unique identifier for the schedule | `"S001"`      |
| `charge_box_id` | ID of the charging station         | `"24P000133"` |
| `connector_id`  | Connector number (must be numeric) | `"1"`         |
| `id_tag`        | User/vehicle ID tag                | `"APP-00001"` |
| `start_time`    | Start time in HH:MM format         | `"14:40"`     |
| `stop_time`     | Stop time in HH:MM format          | `"14:42"`     |

### Example Schedule

```json
[
  {
    "schedule_id": "S001",
    "charge_box_id": "24P000133",
    "connector_id": "1",
    "id_tag": "APP-00001",
    "start_time": "14:40",
    "stop_time": "14:42"
  },
  {
    "schedule_id": "S002",
    "charge_box_id": "24P000133",
    "connector_id": "1",
    "id_tag": "APP-00002",
    "start_time": "14:44",
    "stop_time": "14:46"
  }
]
```

## Validation

The system performs comprehensive validation on both configuration and schedule files:

### Configuration Validation

- Checks for required fields
- Validates JSON format
- Provides clear error messages for missing or invalid configuration

### Schedule Validation

- Validates required fields are present
- Checks for duplicate schedule IDs
- Ensures connector IDs are numeric
- Validates time formats
- Ensures stop time is after start time
- Detects overlapping schedules for the same charge box and connector

## Error Handling

The system includes robust error handling:

- **Configuration Errors**: Clear error messages and graceful exit
- **Schedule Validation**: Detailed error reporting for each validation failure
- **WebDriver Errors**: Automatic retry with configurable attempts
- **Session Expiry**: Automatic re-authentication
- **Network Issues**: Retry mechanism for failed operations
- **Graceful Shutdown**: Proper signal handling and resource cleanup

## Health Monitoring

The scheduler includes comprehensive health monitoring to ensure reliable operation:

### Health Check Features

- **Periodic Health Checks**: Automatically checks system health at configurable intervals
- **WebDriver Responsiveness**: Verifies WebDriver is still responsive
- **Authentication Status**: Ensures user is still logged in
- **Automatic Recovery**: Attempts to re-authenticate on failures
- **Failure Tracking**: Monitors consecutive failures and triggers shutdown if needed
- **Health Status Logging**: Periodic health status reports

### Health Check Process

1. **WebDriver Check**: Verifies WebDriver is initialized and responsive
2. **Authentication Check**: Ensures user session is still valid
3. **Recovery Attempt**: If checks fail, attempts to re-authenticate
4. **Failure Tracking**: Counts consecutive failures
5. **Shutdown Trigger**: If too many failures occur, triggers graceful shutdown

### Configuration Options

| Option                      | Description                                  | Default           |
| --------------------------- | -------------------------------------------- | ----------------- |
| `HEALTH_CHECK_ENABLED`      | Enable/disable health monitoring             | `true`            |
| `HEALTH_CHECK_INTERVAL`     | How often to perform health checks (seconds) | `300` (5 minutes) |
| `HEALTH_CHECK_MAX_FAILURES` | Max consecutive failures before shutdown     | `5`               |

### Health Check Logs

```
[2025-08-12 11:47:36] INFO: 🏥 Health Status: HEALTHY | Last check: 300s ago
[2025-08-12 11:47:37] WARNING: Health check failed (attempt 1): Authentication failed
[2025-08-12 11:47:38] ERROR: Health check failed 3 times. Attempting recovery...
[2025-08-12 11:47:39] INFO: ✅ Recovery successful - re-authenticated
```

## Graceful Shutdown

The scheduler supports graceful shutdown through signal handling:

### Supported Signals

- **SIGINT** (Ctrl+C): Interrupt signal for manual shutdown
- **SIGTERM**: Termination signal for system shutdown

### Shutdown Process

1. **Signal Reception**: Catches shutdown signals and sets shutdown flag
2. **Loop Termination**: Stops the main scheduling loop gracefully
3. **Resource Cleanup**: Closes WebDriver and other resources
4. **Logging**: Records shutdown process for monitoring

### Usage

```bash
# Start the scheduler
python schedule.py

# Gracefully shutdown with Ctrl+C
# The scheduler will:
# - Stop processing new operations
# - Complete any in-progress operations
# - Close WebDriver cleanly
# - Log shutdown completion
```

## Advanced Logging

The system provides comprehensive logging with advanced features:

### Logging Features

- **Rotating File Logs**: Automatic log rotation with configurable size and backup count
- **Console Output**: Real-time logging to console for monitoring
- **Configurable Levels**: Adjustable logging level (DEBUG, INFO, WARNING, ERROR)
- **Performance Metrics**: Operation timing and performance tracking
- **System Statistics**: Memory, CPU, and resource usage monitoring
- **Log Maintenance**: Automatic archiving and cleanup of old logs
- **Structured Format**: Timestamped entries with emojis for easy reading

### Log File Management

- **Automatic Rotation**: Logs rotate when they reach the configured size limit
- **Backup Files**: Keeps multiple backup files (configurable count)
- **Archiving**: Moves old logs to archive directory after 30 days
- **Cleanup**: Removes archived logs older than 90 days
- **Disk Space Protection**: Prevents log files from consuming too much disk space

### Performance Monitoring

The system tracks performance metrics for all operations:

```
[2025-08-12 11:47:36] INFO: ✅ Start Operation completed in 2.34s
[2025-08-12 11:47:37] INFO: ✅ Stop Operation completed in 1.89s
[2025-08-12 11:47:38] WARNING: 🐌 Slow operation detected: Start Operation took 12.45s
```

### System Statistics

Periodic system statistics are logged every 2 hours:

```
[2025-08-12 11:47:36] INFO: 📊 System Statistics:
[2025-08-12 11:47:36] INFO:   💾 Memory Usage: 45.2MB (Process) | 67.3% (System)
[2025-08-12 11:47:36] INFO:   🖥️  CPU Usage: 2.1%
[2025-08-12 11:47:36] INFO:   📁 Log File Size: 1.23MB
[2025-08-12 11:47:36] INFO:   ⏱️  Uptime: 3600s
```

### Log Maintenance

- **Archiving**: Old log files are moved to `archive/` directory
- **Cleanup**: Very old archived files are automatically deleted
- **Monitoring**: Log file sizes and disk usage are tracked
- **Error Handling**: Graceful handling of log maintenance failures

## Metrics & Monitoring

The system provides comprehensive metrics collection and monitoring capabilities:

### Metrics Collection

The system tracks various operational metrics:

- **Operation Counts**: Number of start/stop operations
- **Success Rates**: Percentage of successful operations
- **Performance Metrics**: Operation timing and response times
- **Error Tracking**: Different types of errors and their frequencies
- **Health Metrics**: Health check failures and recovery attempts
- **Session Data**: Charging session durations and patterns

### Metrics Summary

Periodic metrics summaries are logged every 4 hours:

```
[2025-08-12 11:47:36] INFO: 📊 Metrics Summary:
[2025-08-12 11:47:36] INFO:   🔄 Operations: 15 started, 12 stopped
[2025-08-12 11:47:36] INFO:   ✅ Success Rate: 93.3%
[2025-08-12 11:47:36] INFO:   ❌ Failed Operations: 2
[2025-08-12 11:47:36] INFO:   🔁 Retry Attempts: 3
[2025-08-12 11:47:36] INFO:   🐌 Slow Operations: 1
[2025-08-12 11:47:36] INFO:   ⏱️  Avg Operation Time: 2.34s
[2025-08-12 11:47:36] INFO:   ⏰ Avg Session Duration: 120.5s
[2025-08-12 11:47:36] INFO:   🏥 Health Check Failures: 0
[2025-08-12 11:47:36] INFO:   ⏱️  Uptime: 4.2 hours
[2025-08-12 11:47:36] INFO:   🕐 Last Operation: 180s ago
[2025-08-12 11:47:36] INFO:   🚨 Error Breakdown:
[2025-08-12 11:47:36] INFO:     - WebDriverError: 1 occurrences
[2025-08-12 11:47:36] INFO:     - AuthenticationError: 1 occurrences
```

### External Monitoring

Metrics are exported to `metrics.json` for external monitoring systems:

```json
{
  "operations_started": 15,
  "operations_stopped": 12,
  "failed_operations": 2,
  "success_rate": 93.3,
  "retry_attempts": 3,
  "health_check_failures": 0,
  "slow_operations": 1,
  "avg_operation_time": 2.34,
  "avg_session_duration": 120.5,
  "total_runtime": 15120.0,
  "last_operation_time": 1641234567.89,
  "error_counts": {
    "WebDriverError": 1,
    "AuthenticationError": 1
  },
  "uptime_hours": 4.2,
  "timestamp": "2025-08-12T11:47:36",
  "timestamp_unix": 1641234567.89
}
```

### Monitoring Features

- **Real-time Tracking**: Metrics are updated in real-time
- **Daily Resets**: Metrics reset daily for clean tracking
- **Performance Alerts**: Slow operations are flagged
- **Error Analysis**: Detailed error breakdown and tracking
- **Session Analytics**: Charging session duration analysis
- **Health Monitoring**: Integration with health check system

## Security Considerations

- Store sensitive credentials securely
- Use environment variables for production deployments
- Regularly rotate passwords
- Monitor log files for suspicious activity
- Use HTTPS for STEVE_URL in production

## Troubleshooting

### Common Issues

1. **Configuration File Not Found**

   - Ensure `config.json` exists in the same directory as `schedule.py`
   - Check file permissions

2. **Invalid JSON**

   - Validate JSON syntax using online tools
   - Check for missing commas or brackets

3. **Missing Required Fields**

   - Ensure all required fields are present in `config.json`
   - Check field names for typos

4. **Schedule Validation Errors**

   - Review error messages in logs
   - Check for overlapping schedules
   - Ensure time formats are correct (HH:MM)

5. **WebDriver Issues**

   - Ensure Chrome/Chromium is installed
   - Check ChromeDriver compatibility
   - Try running without headless mode for debugging

6. **urllib3 Connection Warnings**
   - These warnings appear during shutdown and are normal
   - They indicate the browser was already closed when WebDriver tried to close it
   - Set `SUPPRESS_URLLIB3_WARNINGS` to `true` in config.json to hide them
   - These warnings don't affect functionality

### Debug Mode

To enable debug logging, set `LOG_LEVEL` to `"DEBUG"` in your `config.json`:

```json
{
  "LOG_LEVEL": "DEBUG"
}
```

## License

[Your License Here]

## Contributing

[Your Contributing Guidelines Here]
