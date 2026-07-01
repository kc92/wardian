"""
Email service using Mailgun for transactional emails

Handles user verification, password reset, and notification emails.
"""

import os
import logging
from datetime import datetime
from typing import Optional
import requests

logger = logging.getLogger(__name__)

# Mailgun configuration
MAILGUN_API_KEY = os.getenv("MAILGUN_API_KEY")
MAILGUN_DOMAIN = os.getenv("MAILGUN_DOMAIN", "")
MAILGUN_FROM_EMAIL = os.getenv("MAILGUN_FROM_EMAIL", "noreply@example.com")
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5173")


class EmailService:
    """Email service for sending transactional emails via Mailgun"""

    def __init__(self):
        self.api_key = MAILGUN_API_KEY
        self.domain = MAILGUN_DOMAIN
        self.from_email = MAILGUN_FROM_EMAIL
        self.api_url = f"https://api.mailgun.net/v3/{self.domain}/messages"

    def _send_email(
        self,
        to_email: str,
        subject: str,
        html_body: str,
        text_body: Optional[str] = None
    ) -> bool:
        """
        Send an email via Mailgun API.

        Args:
            to_email: Recipient email address
            subject: Email subject
            html_body: HTML email body
            text_body: Plain text fallback (optional)

        Returns:
            True if sent successfully, False otherwise
        """
        if not self.api_key:
            logger.warning("Mailgun API key not configured, skipping email send")
            return False

        try:
            response = requests.post(
                self.api_url,
                auth=("api", self.api_key),
                data={
                    "from": f"Wardian <{self.from_email}>",
                    "to": to_email,
                    "subject": subject,
                    "html": html_body,
                    "text": text_body or self._strip_html(html_body),
                },
                timeout=10  # 10 second timeout to prevent hanging requests
            )

            if response.status_code == 200:
                logger.info(f"Email sent successfully to {to_email}")
                return True
            else:
                logger.error(f"Failed to send email to {to_email}: {response.status_code} - {response.text}")
                return False

        except Exception as e:
            logger.error(f"Error sending email to {to_email}: {str(e)}")
            return False

    def _strip_html(self, html: str) -> str:
        """Simple HTML tag stripper for plain text fallback"""
        import re
        return re.sub(r'<[^>]+>', '', html)

    async def send_verification_email(self, to_email: str, verification_token: str) -> bool:
        """
        Send email verification link.

        Args:
            to_email: User's email address
            verification_token: Verification token

        Returns:
            True if sent successfully
        """
        verification_link = f"{FRONTEND_URL}/verify-email?token={verification_token}"

        subject = "Verify your Wardian account"
        html_body = f"""
        <html>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                <h1 style="color: #4F46E5;">Welcome to Wardian!</h1>

                <p>Thanks for signing up! Please verify your email address by clicking the link below:</p>

                <p style="margin: 30px 0;">
                    <a href="{verification_link}"
                       style="background-color: #4F46E5; color: white; padding: 12px 24px;
                              text-decoration: none; border-radius: 6px; display: inline-block;">
                        Verify Email Address
                    </a>
                </p>

                <p>Or copy and paste this link into your browser:</p>
                <p style="background-color: #f3f4f6; padding: 10px; border-radius: 4px; word-break: break-all;">
                    {verification_link}
                </p>

                <p style="color: #666; font-size: 14px; margin-top: 40px;">
                    This link will expire in 24 hours. If you didn't create an account with Wardian,
                    you can safely ignore this email.
                </p>

                <hr style="border: none; border-top: 1px solid #e5e7eb; margin: 30px 0;">

                <p style="color: #666; font-size: 12px;">
                    The Wardians Protecting Your Community<br>
                    <a href="https://github.com/kc92/wardian" style="color: #4F46E5;">Wardian on GitHub</a>
                </p>
            </div>
        </body>
        </html>
        """

        return self._send_email(to_email, subject, html_body)

    async def send_password_reset_email(self, to_email: str, reset_token: str) -> bool:
        """
        Send password reset link.

        Args:
            to_email: User's email address
            reset_token: Password reset token

        Returns:
            True if sent successfully
        """
        reset_link = f"{FRONTEND_URL}/reset-password?token={reset_token}"

        subject = "Reset your Wardian password"
        html_body = f"""
        <html>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                <h1 style="color: #4F46E5;">Password Reset Request</h1>

                <p>We received a request to reset your password. Click the link below to create a new password:</p>

                <p style="margin: 30px 0;">
                    <a href="{reset_link}"
                       style="background-color: #4F46E5; color: white; padding: 12px 24px;
                              text-decoration: none; border-radius: 6px; display: inline-block;">
                        Reset Password
                    </a>
                </p>

                <p>Or copy and paste this link into your browser:</p>
                <p style="background-color: #f3f4f6; padding: 10px; border-radius: 4px; word-break: break-all;">
                    {reset_link}
                </p>

                <p style="color: #666; font-size: 14px; margin-top: 40px;">
                    This link will expire in 1 hour. If you didn't request a password reset,
                    you can safely ignore this email - your password will not be changed.
                </p>

                <hr style="border: none; border-top: 1px solid #e5e7eb; margin: 30px 0;">

                <p style="color: #666; font-size: 12px;">
                    The Wardians Protecting Your Community<br>
                    <a href="https://github.com/kc92/wardian" style="color: #4F46E5;">Wardian on GitHub</a>
                </p>
            </div>
        </body>
        </html>
        """

        return self._send_email(to_email, subject, html_body)

    async def send_welcome_email(self, to_email: str) -> bool:
        """
        Send welcome email after email verification.

        Args:
            to_email: User's email address

        Returns:
            True if sent successfully
        """
        subject = "Welcome to Wardian - Get Started!"
        html_body = f"""
        <html>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                <h1 style="color: #4F46E5;">Welcome to Wardian!</h1>

                <p>Your email has been verified and your account is ready to use.</p>

                <h2 style="color: #1F2937; margin-top: 30px;">Next Steps:</h2>

                <ol style="line-height: 2;">
                    <li>Choose your subscription plan</li>
                    <li>Create your first API key</li>
                    <li>Install the Minecraft plugin</li>
                    <li>Configure your moderation settings</li>
                </ol>

                <p style="margin: 30px 0;">
                    <a href="{FRONTEND_URL}/subscribe"
                       style="background-color: #4F46E5; color: white; padding: 12px 24px;
                              text-decoration: none; border-radius: 6px; display: inline-block;">
                        View Plans & Pricing
                    </a>
                </p>

                <p>You're currently on a 7-day free trial. Explore all features and upgrade when you're ready!</p>

                <hr style="border: none; border-top: 1px solid #e5e7eb; margin: 30px 0;">

                <p style="color: #666; font-size: 12px;">
                    Need help? Check out the <a href="https://github.com/kc92/wardian" style="color: #4F46E5;">documentation on GitHub</a>.
                </p>
            </div>
        </body>
        </html>
        """

        return self._send_email(to_email, subject, html_body)


# Global email service instance
email_service = EmailService()
