"""
Utility functions for validation and common tasks.
"""
import os
import re
from .exceptions import FileValidationError, EmailValidationError
from .config import logger

def validate_email(email: str) -> None:
    """
    Validate the format of an email address.
    """
    email_regex = re.compile(
        r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
    )
    if not email_regex.match(email):
        logger.error(f"Invalid email format: {email}")
        raise EmailValidationError(f"Invalid email address format: {email}")

def validate_docx_file(file_path: str) -> None:
    """
    Check if the file exists and is a DOCX file.
    """
    if not os.path.exists(file_path):
        logger.error(f"File not found: {file_path}")
        raise FileValidationError(f"The file {file_path} does not exist.")
    
    if not file_path.lower().endswith(".docx"):
        logger.error(f"Invalid file extension: {file_path}")
        raise FileValidationError(f"The file {file_path} is not a valid DOCX file.")
