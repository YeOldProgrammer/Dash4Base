import os
import secrets
from pydantic_settings import BaseSettings
from pydantic import Field
from dotenv import load_dotenv

# Determine project root
basedir = os.path.abspath(os.path.dirname(os.path.dirname(__file__)))
config_path = os.path.join(basedir, 'instance', 'config.env')

# Check if config.env exists, if not create it
if not os.path.exists(config_path):
    print(f"Config file not found at {config_path}. Creating default configuration.")
    os.makedirs(os.path.dirname(config_path), exist_ok=True)
    
    default_config = f"""SECRET_KEY={secrets.token_hex(32)}
DATABASE_URL=sqlite:///instance/app_db.sqlite
WEB_SERVER_TYPE=flask
HOST_IP=127.0.0.1
HOST_PORT=8080
LOG_LEVEL=DEBUG
LOG_FORMAT=text
LOG_ROLLOVER_HOUR=0
LOG_BACKUP_COUNT=4
MAIL_SERVER=localhost
MAIL_PORT=25
MAIL_USERNAME=
MAIL_PASSWORD=
MAIL_USE_TLS=False
MAIL_USE_SSL=False
MAIL_DEFAULT_SENDER=noreply@example.com
MAIL_SUBJECT_PREFIX=
MAX_FAILED_LOGINS_15_MIN=5
MAX_FAILED_LOGINS_2_HOURS=10
DASH_SUPPRESS_CALLBACK_EXCEPTIONS=True
DASH_CALLBACK_DEBUG_REGISTER=False
DASH_CALLBACK_DEBUG_EXECUTE=False
ENV_NAME=dev
"""
    with open(config_path, 'w') as f:
        f.write(default_config)

# Load environment variables from .env file
load_dotenv(dotenv_path=config_path)

class Settings(BaseSettings):
    # Critical environment variables
    ENV_NAME: str = Field(..., validation_alias='ENV_NAME')
    SECRET_KEY: str = Field(..., validation_alias='SECRET_KEY')
    DATABASE_URL: str = Field(..., validation_alias='DATABASE_URL')

    # Web Server Configuration
    WEB_SERVER_TYPE: str = Field('flask', validation_alias='WEB_SERVER_TYPE')
    HOST_IP: str = Field('0.0.0.0', validation_alias='HOST_IP')
    HOST_PORT: int = Field(8080, validation_alias='HOST_PORT')

    # Logging Configuration
    LOG_LEVEL: str = Field('DEBUG', validation_alias='LOG_LEVEL')
    LOG_FORMAT: str = Field('text', validation_alias='LOG_FORMAT')
    LOG_ROLLOVER_HOUR: int = Field(0, validation_alias='LOG_ROLLOVER_HOUR')
    LOG_BACKUP_COUNT: int = Field(7, validation_alias='LOG_BACKUP_COUNT')
    LOG_FILE_PATH: str = Field('instance/logs/app.log', validation_alias='LOG_FILE_PATH')

    # Email Configuration (for confirmation)
    MAIL_SERVER: str = Field('localhost', validation_alias='MAIL_SERVER')
    MAIL_PORT: int = Field(25, validation_alias='MAIL_PORT')
    MAIL_USERNAME: str = Field(None, validation_alias='MAIL_USERNAME')
    MAIL_PASSWORD: str = Field(None, validation_alias='MAIL_PASSWORD')
    MAIL_USE_TLS: bool = Field(False, validation_alias='MAIL_USE_TLS')
    MAIL_USE_SSL: bool = Field(False, validation_alias='MAIL_USE_SSL')
    MAIL_DEFAULT_SENDER: str = Field('noreply@example.com', validation_alias='MAIL_DEFAULT_SENDER')
    MAIL_SUBJECT_PREFIX: str = Field(None, validation_alias='MAIL_SUBJECT_PREFIX')

    # Security Configuration
    MAX_FAILED_LOGINS_15_MIN: int = Field(5, validation_alias='MAX_FAILED_LOGINS_15_MIN')
    MAX_FAILED_LOGINS_2_HOURS: int = Field(10, validation_alias='MAX_FAILED_LOGINS_2_HOURS')

    # Dash Configuration
    DASH_SUPPRESS_CALLBACK_EXCEPTIONS: bool = Field(True, validation_alias='DASH_SUPPRESS_CALLBACK_EXCEPTIONS')
    DASH_CALLBACK_DEBUG_REGISTER: bool = Field(False, validation_alias='DASH_CALLBACK_DEBUG_REGISTER')
    DASH_CALLBACK_DEBUG_EXECUTE: bool = Field(False, validation_alias='DASH_CALLBACK_DEBUG_EXECUTE')

    class Config:
        env_file = "instance/config.env"
        env_file_encoding = 'utf-8'
        extra = 'ignore'

try:
    settings = Settings()
    
    # Ensure the instance directory exists for SQLite and resolve absolute path
    if settings.DATABASE_URL.startswith('sqlite:///'):
        db_path = settings.DATABASE_URL.replace('sqlite:///', '')
        
        # If it's a relative path, make it absolute based on project root
        if not os.path.isabs(db_path):
            db_path = os.path.join(basedir, db_path)
            # Update the setting to use the absolute path
            settings.DATABASE_URL = f'sqlite:///{db_path}'
            
        os.makedirs(os.path.dirname(db_path), exist_ok=True)

except Exception as e:
    print(f"Error loading configuration: {e}")
    raise e
