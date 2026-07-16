import os
import sys

try:
    from docx import Document
except ImportError:
    print("Error: 'python-docx' is not installed.")
    print("Please run: pip install python-docx")
    sys.exit(1)

def main():
    # 1. Create a generated folder in the project root if it does not exist.
    output_dir = "generated"
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    output_path = os.path.join(output_dir, "test.docx")

    # 2. Use python-docx to create the document
    doc = Document()
    
    # 3. Title: Test AI Notes
    doc.add_heading("Test AI Notes", level=0)
    
    # 4. Add a heading
    doc.add_heading("Sample Overview", level=1)
    
    # 5. Add 3 sample paragraphs
    doc.add_paragraph("This is the first sample paragraph. It acts as placeholder content to ensure the DOCX generation and email attachment features work correctly without relying on the full LMS flow.")
    
    doc.add_paragraph("This is the second sample paragraph. The python-docx library allows us to programmatically build word documents with rich text structures like titles, headings, and multiple blocks of text.")
    
    doc.add_paragraph("This is the third sample paragraph. This generated document will be saved locally and then used by the test_email.py script to verify that the email module successfully sends attachments.")

    # 6. Save the document as generated/test.docx
    doc.save(output_path)
    
    # 7. Print success message
    print("Dummy DOCX created successfully.")

if __name__ == "__main__":
    main()
