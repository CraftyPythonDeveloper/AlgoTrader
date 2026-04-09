import os
import json
import base64
import hashlib
from datetime import datetime, timezone
from dotenv import load_dotenv
from Crypto.Cipher import AES
from Crypto.Util.Padding import unpad
from urllib.parse import unquote


TOKEN_FILE = 'token.json'
load_dotenv()
AES_KEY = os.getenv("AESKey", "")

def decrypt_payload(encrypted_text: str) -> dict:
    """
    Decrypts the AES encrypted payload returned by Swastika callback using pycryptodome.
    """
    if not AES_KEY:
        raise ValueError("AESKey not found in environment variables.")

    encrypted_text = unquote(encrypted_text)
    encrypted_data = base64.b64decode(encrypted_text)
    
    # Must start with "Salted__"
    if not encrypted_data.startswith(b"Salted__"):
        raise ValueError("Invalid encrypted data format from Swastika callback")
    
    salt = encrypted_data[8:16]
    ciphertext = encrypted_data[16:]
    
    # Derive key and IV (OpenSSL EVP_BytesToKey equivalent)
    key_iv = b""
    prev = b""
    while len(key_iv) < 48:
        prev = hashlib.md5(prev + AES_KEY.encode('utf-8') + salt).digest()
        key_iv += prev
        
    key = key_iv[:32]
    iv = key_iv[32:48]
    
    cipher = AES.new(key, AES.MODE_CBC, iv)
    decrypted_padded = cipher.decrypt(ciphertext)
    
    decrypted = unpad(decrypted_padded, AES.block_size)
    decrypted_str = decrypted.decode('utf-8')
    return json.loads(decrypted_str)

def save_token(token_data: dict):
    """
    Saves the decrypted token data to token.json
    """
    with open(TOKEN_FILE, 'w') as f:
        json.dump(token_data, f, indent=4)

def load_valid_token() -> dict:
    """
    Loads token from token.json and checks if it is expired.
    Returns the token dictionary if valid, or None if invalid/expired/missing.
    """
    if not os.path.exists(TOKEN_FILE):
        return None
        
    try:
        with open(TOKEN_FILE, 'r') as f:
            token_data = json.load(f)
            
        expiry_str = token_data.get('AccessTokenExpiry')
        if not expiry_str:
            return None
            
        # Example format: 2025-11-09T16:04:04.9527223Z
        expiry_clean = expiry_str.replace('Z', '+00:00')
        expiry_dt = datetime.fromisoformat(expiry_clean)
        
        # compare with current UTC time
        current_time = datetime.now(timezone.utc)
        if current_time >= expiry_dt:
            return None # Expired
            
        return token_data
    except Exception as e:
        print(f"Error loading token.json: {e}")
        return None
