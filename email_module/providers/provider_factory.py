from ..config import config
from ..exceptions import ConfigurationError
from .base_provider import BaseEmailProvider
from .smtp_provider import SMTPProvider
from .gmail_provider import GmailProvider
from .sendgrid_provider import SendGridProvider
from .ses_provider import SESProvider
from .resend_provider import ResendProvider
from .mailgun_provider import MailgunProvider

class ProviderFactory:
    """
    Factory for instantiating the correct email provider based on configuration.
    """
    @staticmethod
    def get_provider() -> BaseEmailProvider:
        provider_name = config.email_provider.lower().strip()
        
        if provider_name == "smtp":
            return SMTPProvider()
        elif provider_name == "gmail_api":
            return GmailProvider()
        elif provider_name == "sendgrid":
            return SendGridProvider()
        elif provider_name == "ses":
            return SESProvider()
        elif provider_name == "resend":
            return ResendProvider()
        elif provider_name == "mailgun":
            return MailgunProvider()
        else:
            raise ConfigurationError(f"Unsupported EMAIL_PROVIDER: {provider_name}")
