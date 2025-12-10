"""
Gmail Sender - Sends emails via Gmail SMTP with app password
Located in emails/ folder
"""

import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import os
from dotenv import load_dotenv


class GmailSender:
    def __init__(self):
        """Initialize Gmail sender with credentials from .env"""
        # Load from project root .env
        load_dotenv()
        self.sender_email = os.getenv('GMAIL_ADDRESS')
        self.app_password = os.getenv('GMAIL_APP_PASSWORD')
        
        if not self.sender_email or not self.app_password:
            raise ValueError(
                "Missing GMAIL_ADDRESS or GMAIL_APP_PASSWORD in .env file.\n"
                "See setup_gmail.md for instructions."
            )
    
    def send(self, recipient_email, subject, html_content):
        """
        Send an email via Gmail.
        
        Args:
            recipient_email (str): Email to send to
            subject (str): Email subject
            html_content (str): HTML body content
        
        Returns:
            bool: True if sent successfully
        """
        try:
            # Create message
            msg = MIMEMultipart('alternative')
            msg['Subject'] = subject
            msg['From'] = self.sender_email
            msg['To'] = recipient_email
            
            # Attach HTML
            part = MIMEText(html_content, 'html')
            msg.attach(part)
            
            # Send via Gmail SMTP
            with smtplib.SMTP_SSL('smtp.gmail.com', 465) as server:
                server.login(self.sender_email, self.app_password)
                server.sendmail(self.sender_email, recipient_email, msg.as_string())
            
            print(f"✓ Email sent to {recipient_email}")
            return True
        
        except smtplib.SMTPAuthenticationError:
            print("Authentication failed. Check your GMAIL_APP_PASSWORD in .env")
            return False
        except Exception as e:
            print(f"Error sending email: {str(e)}")
            return False