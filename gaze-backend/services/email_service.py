import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import os
from dotenv import load_dotenv

load_dotenv()


def send_report_email(to_email: str, ad_id: str, report_text: str) -> bool:
    """
    Send the generated report via email using Gmail SMTP.
    
    Requires SMTP_EMAIL and SMTP_PASSWORD in .env
    For Gmail, use an App Password (not your regular password).
    """
    smtp_email = os.getenv("SMTP_EMAIL")
    smtp_password = os.getenv("SMTP_PASSWORD")
    
    if not smtp_email or not smtp_password:
        print("⚠️ SMTP credentials not configured. Skipping email send.")
        return False
    
    try:
        # Build email
        msg = MIMEMultipart("alternative")
        msg["Subject"] = f"AI Reklam Analiz Raporu - {ad_id}"
        msg["From"] = smtp_email
        msg["To"] = to_email
        
        # Plain text version
        text_part = MIMEText(report_text, "plain", "utf-8")
        msg.attach(text_part)
        
        # HTML version (basic formatting)
        html_body = report_text.replace("\n", "<br>")
        html_content = f"""
        <html>
        <body style="font-family: Arial, sans-serif; line-height: 1.8; color: #333; max-width: 800px; margin: 0 auto; padding: 20px;">
            <div style="background: linear-gradient(135deg, #1a1a2e, #16213e); color: white; padding: 30px; border-radius: 12px; margin-bottom: 20px;">
                <h1 style="margin: 0; color: #00d4ff;">🤖 AI Reklam Analiz Raporu</h1>
                <p style="margin: 10px 0 0; opacity: 0.7;">Reklam: {ad_id}</p>
            </div>
            <div style="padding: 20px; background: #f9f9f9; border-radius: 12px;">
                {html_body}
            </div>
            <p style="text-align: center; color: #999; font-size: 12px; margin-top: 20px;">
                Gaze-Driven Ad Effectiveness Dashboard - Powered by Gemini AI
            </p>
        </body>
        </html>
        """
        html_part = MIMEText(html_content, "html", "utf-8")
        msg.attach(html_part)
        
        # Send via Gmail SMTP
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(smtp_email, smtp_password)
            server.sendmail(smtp_email, to_email, msg.as_string())
        
        print(f"✅ Report email sent to {to_email}")
        return True
        
    except Exception as e:
        print(f"❌ Failed to send email: {e}")
        return False
