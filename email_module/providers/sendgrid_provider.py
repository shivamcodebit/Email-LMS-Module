import base64
from ..config import config, logger
from ..exceptions import ProviderError, ProviderConfigurationError
from .base_provider import BaseEmailProvider

try:
    from sendgrid import SendGridAPIClient
    from sendgrid.helpers.mail import Mail, Attachment, FileContent, FileName, FileType, Disposition
except ImportError:
    pass

class SendGridProvider(BaseEmailProvider):
    def send_email(
        self,
        recipient_email: str,
        recipient_name: str,
        subject: str,
        body: str,
        attachment_path: str
    ) -> None:
        logger.info("Provider selected: SendGrid")
        
        api_key = config.sendgrid_api_key
        if not api_key:
            raise ProviderConfigurationError("Missing SENDGRID_API_KEY")
            
        logger.info("Authentication success")
            
        message = Mail(
            from_email=config.email_address,
            to_emails=recipient_email,
            subject=subject,
            plain_text_content=body
        )
        
        with open(attachment_path, 'rb') as f:
            data = f.read()
            
        encoded_file = base64.b64encode(data).decode()
        file_name = attachment_path.replace("\\", "/").split("/")[-1]
        
        attached_file = Attachment(
            FileContent(encoded_file),
            FileName(file_name),
            FileType('application/vnd.openxmlformats-officedocument.wordprocessingml.document'),
            Disposition('attachment')
        )
        message.attachment = attached_file
        logger.info(f"Attachment added: {file_name}")
        
        try:
            sg = SendGridAPIClient(api_key)
            response = sg.send(message)
            if response.status_code >= 400:
                raise ProviderError(f"SendGrid API returned status code {response.status_code}")
            logger.info(f"Email sent successfully to {recipient_email}.")
        except Exception as e:
            raise ProviderError(f"SendGrid error: {str(e)}")
