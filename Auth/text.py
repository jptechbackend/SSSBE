
# Generate or store a secure AES key (must be 32 bytes for AES-256)
# SECRET_KEY = os.getenv("AES_SECRET_KEY", get_random_bytes(32))  # Use environment variable in production
from Crypto.Cipher import AES
import base64
import os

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

# print(encrypt_text("kirtighadage2000@gmail.com"))
# print(encrypt_text("kirti123@2025"))
print(encrypt_text("zambaregita21@gmail.com"))
print(encrypt_text("Gita@1234"))