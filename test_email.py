import os
import json
from dotenv import load_dotenv

# Ensure environment variables are loaded from .env (overriding any old cached terminal variables)
load_dotenv(override=True)

from email_module import send_notes_email

def create_dummy_docx(file_path):
    """
    Creates a generated/ folder and a dummy test.docx file if it doesn't exist.
    """
    if not os.path.exists(file_path):
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        try:
            from docx import Document
        except ImportError:
            print("Error: python-docx is not installed.")
            print("Please run: pip install python-docx")
            return False
            
        doc = Document()
        doc.add_heading("Test AI Notes", level=1)
        doc.add_paragraph("This is a dummy document generated for email testing.")
        doc.save(file_path)
        print(f"Created dummy DOCX file at: {file_path}")
    return True

def main():
    student_email = "sandeeprathour500@gmail.com"
    student_name = "Test Student"
    chapter_title = "AI Introduction"
    docx_file_path = "generated/test.docx"

    # 1. Prepare dummy docx file
    if not create_dummy_docx(docx_file_path):
        return

    # 2. Test send_notes_email
    print("\nTesting send_notes_email function...\n")
    try:
        result = send_notes_email(
            student_email=student_email,
            student_name=student_name,
            chapter_title=chapter_title,
            docx_file_path=docx_file_path
        )
        
        # Print the returned result (formatted)
        print(json.dumps(result, indent=4))
        
        # Show success/failure based on the returned result
        print("\n--- Result Summary ---")
        if result.get("success"):
            print("Success: Email sent successfully.")
        else:
            print(f"Failure: {result.get('message')}")
            
    except Exception as e:
        print(f"Failure: An unexpected exception occurred: {e}")

if __name__ == "__main__":
    import time
    start_time = time.perf_counter()
    main()
    end_time = time.perf_counter()
    print(f"Time taken: {end_time - start_time} seconds")
