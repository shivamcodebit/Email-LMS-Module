"""
Main entry point for sending emails.
"""
from typing import Dict, Any

from .config import logger
from .utils import validate_email, validate_docx_file
from .exceptions import EmailModuleError
from .providers.provider_factory import ProviderFactory

def send_notes_email(
    student_email: str,
    student_name: str,
    chapter_title: str,
    docx_file_path: str
) -> Dict[str, Any]:
    """
    Send an AI-generated notes DOCX file to the student's email.
    
    Args:
        student_email (str): The recipient's email address.
        student_name (str): The name of the student.
        chapter_title (str): The title of the chapter.
        docx_file_path (str): The path to the generated DOCX file.
        
    Returns:
        dict: A dictionary containing 'success' (bool) and 'message' (str).
    """
    logger.info("Email started: Preparing to send notes email.")
    
    try:
        # 1. Validation
        validate_email(student_email)
        validate_docx_file(docx_file_path)
        
        # 2. Build Email Content
        subject = f"Your AI Study Notes - {chapter_title}"
        body = (
            f"Hello {student_name},\n\n"
            f"Your AI-generated study notes are ready.\n\n"
            f"Please find the attached DOCX file.\n\n"
            f"Happy Learning!\n\n"
            f"Regards,\n"
            f"IIT Mandi LMS"
        )
        
        # 3. Retrieve provider and send email
        provider = ProviderFactory.get_provider()
        provider.send_email(
            recipient_email=student_email,
            recipient_name=student_name,
            subject=subject,
            body=body,
            attachment_path=docx_file_path
        )
            
        return {
            "success": True,
            "message": "Email sent successfully."
        }
        
    except EmailModuleError as e:
        logger.error(f"Failure reason: {str(e)}")
        return {
            "success": False,
            "message": str(e)
        }
    except Exception as e:
        logger.error(f"Failure reason: Unexpected error - {str(e)}")
        return {
            "success": False,
            "message": "An unexpected error occurred while sending the email."
        }
