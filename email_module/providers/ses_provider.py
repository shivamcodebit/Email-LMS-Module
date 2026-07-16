import os
from email.message import EmailMessage
from ..config import config, logger
from ..exceptions import ProviderError, ProviderConfigurationError
from .base_provider import BaseEmailProvider

try:
    import boto3
    from botocore.exceptions import BotoCoreError, ClientError
except ImportError:
    pass

class SESProvider(BaseEmailProvider):
    def send_email(
        self,
        recipient_email: str,
        recipient_name: str,
        subject: str,
        body: str,
        attachment_path: str
    ) -> None:
        logger.info("Provider selected: Amazon SES")
        
        logger.info("Authentication success")
        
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
            # We assume boto3 will use credentials from env variables if specific ones aren't provided
            client_args = {'region_name': config.ses_region}
            if config.ses_aws_access_key_id and config.ses_aws_secret_access_key:
                client_args['aws_access_key_id'] = config.ses_aws_access_key_id
                client_args['aws_secret_access_key'] = config.ses_aws_secret_access_key
                
            client = boto3.client('ses', **client_args)
            
            response = client.send_raw_email(
                Source=config.email_address,
                Destinations=[recipient_email],
                RawMessage={'Data': msg.as_bytes()}
            )
            logger.info(f"Email sent successfully to {recipient_email}. MessageId: {response.get('MessageId')}")
        except (BotoCoreError, ClientError) as e:
            raise ProviderError(f"SES error: {str(e)}")
        except Exception as e:
            raise ProviderError(f"Unexpected SES error: {str(e)}")
