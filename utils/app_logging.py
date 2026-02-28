import logging
import logging.handlers
import os
import json
from datetime import datetime, time
from .config import settings

class ContextFilter(logging.Filter):
    def filter(self, record):
        if not hasattr(record, 'user'):
            record.user = 'anonymous'
        return True

class JsonFormatter(logging.Formatter):
    def format(self, record):
        log_record = {
            'timestamp': datetime.utcnow().isoformat(),
            'level': record.levelname,
            'module': record.module,
            'file': record.filename,
            'line': record.lineno,
            'message': record.getMessage(),
            'user': getattr(record, 'user', 'anonymous')
        }
        return json.dumps(log_record)

def setup_logging():
    log_level_str = settings.LOG_LEVEL.upper()
    log_level = getattr(logging, log_level_str, logging.DEBUG)
    log_format = settings.LOG_FORMAT
    log_file_path = settings.LOG_FILE_PATH
    log_rollover_hour = settings.LOG_ROLLOVER_HOUR
    log_backup_count = settings.LOG_BACKUP_COUNT

    # Ensure log directory exists
    os.makedirs(os.path.dirname(log_file_path), exist_ok=True)

    logger = logging.getLogger()
    logger.setLevel(log_level)

    # File Handler
    # Roll over at midnight, at the specified hour
    file_handler = logging.handlers.TimedRotatingFileHandler(
        log_file_path,
        when='midnight',
        atTime=time(hour=log_rollover_hour),
        backupCount=log_backup_count
    )
    file_handler.setLevel(log_level)

    # Console Handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(log_level)

    # Add Context Filter
    context_filter = ContextFilter()
    file_handler.addFilter(context_filter)
    console_handler.addFilter(context_filter)

    if log_format == 'json':
        formatter = JsonFormatter()
    else:
        formatter = logging.Formatter(
            '%(asctime)s - %(levelname)-7s - %(module)-12s - %(filename)-14s:%(lineno)4d - User:%(user)-10s - %(message)s'
        )

    file_handler.setFormatter(formatter)
    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    LOGGER = logging.getLogger('log_init')
    LOGGER.info("Logging initialized (level=%s)", log_level)
    LOGGER.debug("Debug logging enabled")
