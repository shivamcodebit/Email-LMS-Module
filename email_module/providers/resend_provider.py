from ..config import config, logger
from ..exceptions import ProviderError, ProviderConfigurationError
from .base_provider import BaseEmailProvider

try:
    import resend
except ImportError:
    pass

class ResendProvider(BaseEmailProvider):
    def send_email(
        self,
        recipient_email: str,
        recipient_name: str,
        subject: str,
        body: str,
        attachment_path: str
    ) -> None:
        logger.info("Provider selected: Resend")
        
        api_key = config.resend_api_key
        if not api_key:
            raise ProviderConfigurationError("Missing RESEND_API_KEY")
            
        resend.api_key = api_key
        logger.info("Authentication success")
        
        with open(attachment_path, 'rb') as f:
            file_data = f.read()
            
        file_name = attachment_path.replace("\\", "/").split("/")[-1]
        
        attachments = [
            {
                "filename": file_name,
                "content": list(file_data)
            }
        ]
        logger.info(f"Attachment added: {file_name}")
        
        params = {
            "from": config.email_address,
            "to": [recipient_email],
            "subject": subject,
            "text": body,
            "attachments": attachments
        }
        
        try:
            email = resend.Emails.send(params)
            logger.info(f"Email sent successfully to {recipient_email}.")
        except Exception as e:
            raise ProviderError(f"Resend error: {str(e)}")
