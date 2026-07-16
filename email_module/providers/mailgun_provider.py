import requests
from ..config import config, logger
from ..exceptions import ProviderError, ProviderConfigurationError
from .base_provider import BaseEmailProvider

class MailgunProvider(BaseEmailProvider):
    def send_email(
        self,
        recipient_email: str,
        recipient_name: str,
        subject: str,
        body: str,
        attachment_path: str
    ) -> None:
        logger.info("Provider selected: Mailgun")
        
        api_key = config.mailgun_api_key
        domain = config.mailgun_domain
        
        if not api_key or not domain:
            raise ProviderConfigurationError("Missing MAILGUN_API_KEY or MAILGUN_DOMAIN")
            
        logger.info("Authentication success")
        
        url = f"https://api.mailgun.net/v3/{domain}/messages"
        
        data = {
            "from": config.email_address,
            "to": recipient_email,
            "subject": subject,
            "text": body
        }
        
        file_name = attachment_path.replace("\\", "/").split("/")[-1]
        logger.info(f"Attachment added: {file_name}")
        
        try:
            with open(attachment_path, 'rb') as f:
                files = [("attachment", (file_name, f.read()))]
                
            response = requests.post(
                url,
                auth=("api", api_key),
                data=data,
                files=files
            )
            
            response.raise_for_status()
            logger.info(f"Email sent successfully to {recipient_email}.")
        except requests.exceptions.RequestException as e:
            raise ProviderError(f"Mailgun HTTP error: {str(e)}")
        except Exception as e:
            raise ProviderError(f"Mailgun error: {str(e)}")
