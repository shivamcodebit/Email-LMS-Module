import smtplib
import ssl
from email.message import EmailMessage

from ..config import config, logger
from ..exceptions import ProviderError, ProviderConfigurationError
from .base_provider import BaseEmailProvider

class SMTPProvider(BaseEmailProvider):
    def send_email(
        self,
        recipient_email: str,
        recipient_name: str,
        subject: str,
        body: str,
        attachment_path: str
    ) -> None:
        logger.info("Provider selected: SMTP")
        
        msg = EmailMessage()
        msg['Subject'] = subject
        msg['From'] = config.email_address
        msg['To'] = recipient_email
        msg.set_content(body)
        
        with open(attachment_path, 'rb') as f:
            file_data = f.read()
            
        file_name = attachment_path.replace("\\", "/").split("/")[-1]
        msg.add_attachment(
            file_data,
            maintype='application',
            subtype='vnd.openxmlformats-officedocument.wordprocessingml.document',
            filename=file_name
        )
        logger.info(f"Attachment added: {file_name}")
        
        try:
            if config.smtp_port == 465:
                context = ssl.create_default_context()
                with smtplib.SMTP_SSL(config.smtp_server, config.smtp_port, timeout=30, context=context) as server:
                    server.login(config.email_address, config.email_app_password)
                    logger.info("Authentication success")
                    logger.info("SMTP connected and authenticated.")
                    
                    server.send_message(msg)
                    logger.info(f"Email sent successfully to {recipient_email}.")
            else:
                with smtplib.SMTP(config.smtp_server, config.smtp_port, timeout=30) as server:
                    server.starttls()
                    server.login(config.email_address, config.email_app_password)
                    logger.info("Authentication success")
                    logger.info("SMTP connected and authenticated.")
                    
                    server.send_message(msg)
                    logger.info(f"Email sent successfully to {recipient_email}.")
                    
        except smtplib.SMTPAuthenticationError:
            raise ProviderError("SMTP login failure: Wrong credentials.")
        except TimeoutError:
            raise ProviderError("SMTP connection timeout.")
        except smtplib.SMTPException as e:
            raise ProviderError(f"SMTP error occurred: {str(e)}")
        except Exception as e:
            raise ProviderError(f"Network or connection error: {str(e)}")
