# Email Module for IIT Mandi LMS

A robust, multi-provider email module using the Provider Pattern. It supports seamless switching between SMTP, Gmail API, SendGrid, Amazon SES, Resend, and Mailgun.

## Architecture

This module follows a Provider Pattern. The existing LMS project calls the same `send_notes_email()` function, which delegates the request to the configured provider using a Factory class.

## Setup & Configuration

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Set `EMAIL_PROVIDER` in your `.env` or system environment:
```env
EMAIL_PROVIDER=smtp
```
Possible values: `smtp`, `gmail_api`, `sendgrid`, `ses`, `resend`, `mailgun`.

### 1. SMTP Setup (Default)
```env
EMAIL_PROVIDER=smtp
EMAIL_ADDRESS=your_email@gmail.com
EMAIL_APP_PASSWORD=your_16_character_app_password
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=465
```

### 2. Gmail API Setup
Generates a token locally and uses Google's official API.
```env
EMAIL_PROVIDER=gmail_api
EMAIL_ADDRESS=your_email@gmail.com
GMAIL_CREDENTIALS_JSON=credentials.json
GMAIL_TOKEN_JSON=token.json
```
- Download OAuth 2.0 Client credentials from Google Cloud Console.
- Save it as `credentials.json` in the root folder.

### 3. SendGrid Setup
```env
EMAIL_PROVIDER=sendgrid
EMAIL_ADDRESS=your_email@domain.com
SENDGRID_API_KEY=your_sendgrid_api_key
```

### 4. Amazon SES Setup
```env
EMAIL_PROVIDER=ses
EMAIL_ADDRESS=your_email@domain.com
SES_AWS_ACCESS_KEY_ID=your_aws_key
SES_AWS_SECRET_ACCESS_KEY=your_aws_secret
SES_REGION=us-east-1
```
- Ensure the email address is verified in the AWS SES Console.

### 5. Resend Setup
```env
EMAIL_PROVIDER=resend
EMAIL_ADDRESS=onboarding@resend.dev
RESEND_API_KEY=your_resend_api_key
```

### 6. Mailgun Setup
```env
EMAIL_PROVIDER=mailgun
EMAIL_ADDRESS=postmaster@yourdomain.com
MAILGUN_API_KEY=your_mailgun_api_key
MAILGUN_DOMAIN=yourdomain.com
```

## How to Call `send_notes_email()`

The interface remains exactly the same. No LMS code needs to change.

```python
from email_module.email_sender import send_notes_email

response = send_notes_email(
    student_email="student@example.com",
    student_name="Rahul",
    chapter_title="Introduction to AI",
    docx_file_path="generated/notes.docx"
)

print(response)
```

## Testing

1. Configure your `.env` file with the provider of your choice.
2. Run the test script:
```bash
python test_email.py
```
