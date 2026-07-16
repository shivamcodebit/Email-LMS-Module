"""
Configuration settings for the email module.
Reads necessary credentials from environment variables.
"""
import os
import logging
from typing import Optional
from .exceptions import ConfigurationError

def get_env_var(var_name: str, required: bool = True) -> Optional[str]:
    """Retrieve an environment variable."""
    val = os.getenv(var_name)
    if required and not val:
        raise ConfigurationError(f"Missing required environment variable: {var_name}")
    return val

class Config:
    @property
    def email_address(self) -> str:
        return get_env_var("EMAIL_ADDRESS")
    
    @property
    def email_app_password(self) -> str:
        return get_env_var("EMAIL_APP_PASSWORD")
    
    @property
    def smtp_server(self) -> str:
        return get_env_var("SMTP_SERVER", required=False) or "smtp.gmail.com"
        
    @property
    def smtp_port(self) -> int:
        port = get_env_var("SMTP_PORT", required=False) or "587"
        try:
            return int(port)
        except ValueError:
            raise ConfigurationError(f"Invalid SMTP_PORT: {port}")

    @property
    def email_provider(self) -> str:
        return get_env_var("EMAIL_PROVIDER", required=False) or "smtp"

    @property
    def sendgrid_api_key(self) -> Optional[str]:
        return get_env_var("SENDGRID_API_KEY", required=False)

    @property
    def ses_aws_access_key_id(self) -> Optional[str]:
        return get_env_var("SES_AWS_ACCESS_KEY_ID", required=False)
        
    @property
    def ses_aws_secret_access_key(self) -> Optional[str]:
        return get_env_var("SES_AWS_SECRET_ACCESS_KEY", required=False)
        
    @property
    def ses_region(self) -> str:
        return get_env_var("SES_REGION", required=False) or "us-east-1"
        
    @property
    def resend_api_key(self) -> Optional[str]:
        return get_env_var("RESEND_API_KEY", required=False)
        
    @property
    def mailgun_api_key(self) -> Optional[str]:
        return get_env_var("MAILGUN_API_KEY", required=False)
        
    @property
    def mailgun_domain(self) -> Optional[str]:
        return get_env_var("MAILGUN_DOMAIN", required=False)
        
    @property
    def gmail_credentials_json(self) -> str:
        return get_env_var("GMAIL_CREDENTIALS_JSON", required=False) or "credentials.json"
        
    @property
    def gmail_token_json(self) -> str:
        return get_env_var("GMAIL_TOKEN_JSON", required=False) or "token.json"

config = Config()

# Setup logging for the module
logger = logging.getLogger("email_module")
if not logger.handlers:
    handler = logging.StreamHandler()
    formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
