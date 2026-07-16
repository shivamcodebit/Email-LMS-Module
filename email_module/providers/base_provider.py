import abc

class BaseEmailProvider(abc.ABC):
    """
    Abstract base class for all email providers.
    """
    
    @abc.abstractmethod
    def send_email(
        self,
        recipient_email: str,
        recipient_name: str,
        subject: str,
        body: str,
        attachment_path: str
    ) -> None:
        """
        Send an email with an attachment.
        
        Args:
            recipient_email (str): The email address of the recipient.
            recipient_name (str): The name of the recipient.
            subject (str): The subject of the email.
            body (str): The plain text body of the email.
            attachment_path (str): The local path to the file to attach.
            
        Raises:
            ProviderError: If the email fails to send due to a provider error.
            ProviderConfigurationError: If the provider is not properly configured.
        """
        pass
