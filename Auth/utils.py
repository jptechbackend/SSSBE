import os
from Crypto.Cipher import AES
import base64
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart


# 32-byte (256-bit) AES key (must be the same as in Angular)
SECRET_KEY = b"ThisIsA32ByteLongSecretKey1234!!"
FIXED_NONCE = b"1234567890123456"  # Use a fixed 16-byte nonce

def encrypt_text(plain_text):
    """Encrypts text using AES-256 GCM mode to match Angular encryption"""
    nonce = FIXED_NONCE # Generate 16-byte nonce
    cipher = AES.new(SECRET_KEY, AES.MODE_GCM, nonce=nonce)
    
    ciphertext, tag = cipher.encrypt_and_digest(plain_text.encode())  # Encrypt and generate tag
    
    # Combine (nonce + tag + ciphertext) and encode as Base64 (to match Angular)
    encrypted_data = base64.urlsafe_b64encode(nonce + tag + ciphertext).decode()
    return encrypted_data

def decrypt_text(encrypted_text):
    """Decrypts AES-256 GCM encrypted text from Angular"""
    try:
        # Decode Base64
        encrypted_data = base64.urlsafe_b64decode(encrypted_text)
        
        nonce = encrypted_data[:16]  # Extract nonce (first 16 bytes)
        tag = encrypted_data[16:32]  # Extract tag (next 16 bytes)
        ciphertext = encrypted_data[32:]  # Extract encrypted content

        cipher = AES.new(SECRET_KEY, AES.MODE_GCM, nonce=nonce)
        decrypted_text = cipher.decrypt_and_verify(ciphertext, tag).decode()  # Decrypt & verify
        return decrypted_text
    except Exception as e:
        return f"Decryption error: {str(e)}"
    
# print(decrypt_text("MTIzNDU2Nzg5MDEyMzQ1NhnhogTXaG6SF40obPhhSG_GXrdb7O8Cx-v-Vnc-A3HF3Bk="))

SENDER_EMAIL = "info@jptechnologie.com"
SENDER_PASSWORD = "408hinsy2n9i"

def send_otp_email(receiver_email, otp_code):
    subject = "Your OTP Verification Code"
    body = f"Dear User,\n\nYour OTP for registration is: {otp_code}\n\nThis code will expire in 10 minutes.\n\nThank you,\nJP Technologie Team"

    message = MIMEMultipart()
    message["From"] = SENDER_EMAIL
    message["To"] = receiver_email
    message["Subject"] = subject
    message.attach(MIMEText(body, "plain"))

    try:
        server = smtplib.SMTP("smtp.zoho.in", 587)
        server.ehlo()
        server.starttls()
        server.login(SENDER_EMAIL, SENDER_PASSWORD)
        server.sendmail(SENDER_EMAIL, receiver_email, message.as_string())
        return True
    except Exception as e:
        print(f"Email send error: {e}")
        return False
    finally:
        server.quit()

def sendResetEmail(receiver_email, reset_link):
    subject = "Password Reset Request"
    body = f"""Dear User,

Please click the link below to reset your password:
{reset_link}

This link will expire in 1 hour.

Thank you,
JP Technologie Team"""

    message = MIMEMultipart()
    message["From"] = SENDER_EMAIL
    message["To"] = receiver_email
    message["Subject"] = subject
    message.attach(MIMEText(body, "plain"))

    try:
        server = smtplib.SMTP("smtp.zoho.in", 587)
        server.ehlo()
        server.starttls()
        server.login(SENDER_EMAIL, SENDER_PASSWORD)
        server.sendmail(SENDER_EMAIL, receiver_email, message.as_string())
        return True
    except Exception as e:
        print(f"Email send error: {e}")
        return False
    finally:
        server.quit()
