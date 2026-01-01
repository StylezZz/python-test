"""
Authentication module for the Financial Risk Entities API
Uses API Key based authentication
"""
from fastapi import Security, HTTPException, status
from fastapi.security import APIKeyHeader
from typing import Optional
import secrets
import hashlib

# API Key header name
API_KEY_NAME = "X-API-Key"
api_key_header = APIKeyHeader(name=API_KEY_NAME, auto_error=False)

# In production, store these in environment variables or a secure database
# For this demo, we'll use a simple dictionary
# You can generate API keys using: secrets.token_urlsafe(32)

VALID_API_KEYS = {
    # Demo API key: demo-api-key-12345
    hashlib.sha256("demo-api-key-12345".encode()).hexdigest(): {
        "name": "Demo User",
        "email": "demo@example.com",
        "active": True
    },
    # Test API key: test-api-key-67890
    hashlib.sha256("test-api-key-67890".encode()).hexdigest(): {
        "name": "Test User",
        "email": "test@example.com",
        "active": True
    },
    # Production API key: prod-api-key-abcdef
    hashlib.sha256("prod-api-key-abcdef".encode()).hexdigest(): {
        "name": "Production User",
        "email": "prod@example.com",
        "active": True
    }
}


def generate_api_key() -> str:
    """
    Generate a new secure API key
    Returns:
        str: A new API key
    """
    return secrets.token_urlsafe(32)


def hash_api_key(api_key: str) -> str:
    """
    Hash an API key for secure storage
    Args:
        api_key: The API key to hash
    Returns:
        str: SHA256 hash of the API key
    """
    return hashlib.sha256(api_key.encode()).hexdigest()


def verify_api_key(api_key: Optional[str]) -> dict:
    """
    Verify if the provided API key is valid
    Args:
        api_key: The API key to verify
    Returns:
        dict: User information if valid
    Raises:
        HTTPException: If API key is invalid or missing
    """
    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API Key is required. Please provide a valid API key in the X-API-Key header.",
            headers={"WWW-Authenticate": "ApiKey"},
        )

    # Hash the provided API key
    api_key_hash = hash_api_key(api_key)

    # Check if the hashed key exists in our valid keys
    if api_key_hash not in VALID_API_KEYS:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid API Key. Please check your credentials.",
        )

    user_info = VALID_API_KEYS[api_key_hash]

    # Check if the API key is active
    if not user_info.get("active", False):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="API Key has been deactivated. Please contact support.",
        )

    return user_info


async def get_api_key(api_key_header: Optional[str] = Security(api_key_header)) -> str:
    """
    Dependency to validate API key from request header
    Args:
        api_key_header: API key from the request header
    Returns:
        str: The validated API key
    Raises:
        HTTPException: If API key is invalid
    """
    verify_api_key(api_key_header)
    return api_key_header


def add_api_key(api_key: str, name: str, email: str) -> bool:
    """
    Add a new API key to the valid keys
    Args:
        api_key: The API key to add
        name: User name
        email: User email
    Returns:
        bool: True if added successfully
    """
    api_key_hash = hash_api_key(api_key)
    VALID_API_KEYS[api_key_hash] = {
        "name": name,
        "email": email,
        "active": True
    }
    return True


def revoke_api_key(api_key: str) -> bool:
    """
    Revoke an API key
    Args:
        api_key: The API key to revoke
    Returns:
        bool: True if revoked successfully
    """
    api_key_hash = hash_api_key(api_key)
    if api_key_hash in VALID_API_KEYS:
        VALID_API_KEYS[api_key_hash]["active"] = False
        return True
    return False


# Print available API keys on startup (remove in production)
def print_demo_credentials():
    """Print demo credentials for testing"""
    print("\n" + "="*60)
    print("DEMO API CREDENTIALS (For Testing Only)")
    print("="*60)
    print("Use these API keys in the X-API-Key header:\n")
    print("1. Demo User:")
    print("   API Key: demo-api-key-12345")
    print("   Email: demo@example.com\n")
    print("2. Test User:")
    print("   API Key: test-api-key-67890")
    print("   Email: test@example.com\n")
    print("3. Production User:")
    print("   API Key: prod-api-key-abcdef")
    print("   Email: prod@example.com")
    print("="*60 + "\n")
