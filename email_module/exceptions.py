"""
Custom exceptions for the email module.
"""

class EmailModuleError(Exception):
    """Base exception for the email module."""
    pass

class ConfigurationError(EmailModuleError):
    """Raised when environment variables are missing or invalid."""
    pass

class FileValidationError(EmailModuleError):
    """Raised when the attachment file is invalid or missing."""
    pass

class EmailValidationError(EmailModuleError):
    """Raised when the provided email address is invalid."""
    pass

class SmtpConnectionError(EmailModuleError):
    """Raised when SMTP connection fails."""
    pass

class EmailSendError(EmailModuleError):
    """Raised when sending the email fails."""
    pass

class ProviderConfigurationError(ConfigurationError):
    """Raised when a specific provider is missing required configuration."""
    pass

class ProviderError(EmailSendError):
    """Raised when a provider encounters an error during execution."""
    pass
