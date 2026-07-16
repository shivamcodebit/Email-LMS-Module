import os
import base64
import socket
from email.message import EmailMessage

# Force IPv4 to prevent WinError 10060 timeouts on some mobile hotspots/networks
old_getaddrinfo = socket.getaddrinfo
def new_getaddrinfo(*args, **kwargs):
    responses = old_getaddrinfo(*args, **kwargs)
    return [res for res in responses if res[0] == socket.AF_INET]
socket.getaddrinfo = new_getaddrinfo
from ..config import config, logger
from ..exceptions import ProviderError, ProviderConfigurationError
from .base_provider import BaseEmailProvider

try:
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from google.auth.transport.requests import Request
    from googleapiclient.discovery import build
    from googleapiclient.errors import HttpError
    GMAIL_DEPS_INSTALLED = True
except ImportError:
    GMAIL_DEPS_INSTALLED = False

class GmailProvider(BaseEmailProvider):
    SCOPES = ['https://www.googleapis.com/auth/gmail.send']

    def __init__(self):
        if not GMAIL_DEPS_INSTALLED:
            raise ProviderConfigurationError(
                "Gmail API libraries are missing. Please run: "
                "pip install google-api-python-client google-auth-httplib2 google-auth-oauthlib"
            )

    def send_email(
        self,
        recipient_email: str,
        recipient_name: str,
        subject: str,
        body: str,
        attachment_path: str
    ) -> None:
        logger.info("Provider selected: Gmail API")
        
        try:
            creds = self._authenticate()
            logger.info("Authentication success")
            
            service = build('gmail', 'v1', credentials=creds)
            
            msg = EmailMessage()
            msg['To'] = recipient_email
            msg['From'] = config.email_address
            msg['Subject'] = subject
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
            
            encoded_message = base64.urlsafe_b64encode(msg.as_bytes()).decode()
            create_message = {'raw': encoded_message}
            
            service.users().messages().send(userId="me", body=create_message).execute()
            logger.info(f"Email sent successfully to {recipient_email}.")
            
        except HttpError as error:
            raise ProviderError(f"Gmail API error: {error}")
        except Exception as e:
            raise ProviderError(f"An error occurred with GmailProvider: {e}")

    def _authenticate(self):
        creds = None
        token_path = config.gmail_token_json
        creds_path = config.gmail_credentials_json
        
        if os.path.exists(token_path):
            creds = Credentials.from_authorized_user_file(token_path, self.SCOPES)
            
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                if not os.path.exists(creds_path):
                    raise ProviderConfigurationError(f"Missing {creds_path} for Gmail API")
                flow = InstalledAppFlow.from_client_secrets_file(creds_path, self.SCOPES)
                creds = flow.run_local_server(port=0)
            
            with open(token_path, 'w') as token:
                token.write(creds.to_json())
                
        return creds
