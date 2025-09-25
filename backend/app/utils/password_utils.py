"""
Password hashing and verification utilities using bcrypt.
"""
from passlib.context import CryptContext
from passlib.hash import bcrypt
import re
from typing import Optional
from app.core.logging_service import get_logger

logger = get_logger(__name__)

# Create password context with bcrypt
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    """
    Hash a password using bcrypt.
    
    Args:
        password: Plain text password to hash
        
    Returns:
        Hashed password string
    """
    try:
        hashed = pwd_context.hash(password)
        logger.debug("Password hashed successfully")
        return hashed
    except Exception as e:
        logger.error(f"Failed to hash password: {e}")
        raise ValueError("Failed to hash password")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verify a password against its hash.
    
    Args:
        plain_password: Plain text password to verify
        hashed_password: Hashed password to verify against
        
    Returns:
        True if password matches, False otherwise
    """
    try:
        result = pwd_context.verify(plain_password, hashed_password)
        logger.debug(f"Password verification result: {result}")
        return result
    except Exception as e:
        logger.error(f"Failed to verify password: {e}")
        return False


def validate_password_strength(password: str) -> tuple[bool, Optional[str]]:
    """
    Validate password strength according to security requirements.
    
    Requirements:
    - At least 8 characters long
    - At least one uppercase letter
    - At least one lowercase letter
    - At least one digit
    - At least one special character
    
    Args:
        password: Password to validate
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    if not password:
        return False, "Password is required"
    
    if len(password) < 8:
        return False, "Password must be at least 8 characters long"
    
    if len(password) > 128:
        return False, "Password must be no more than 128 characters long"
    
    if not re.search(r'[A-Z]', password):
        return False, "Password must contain at least one uppercase letter"
    
    if not re.search(r'[a-z]', password):
        return False, "Password must contain at least one lowercase letter"
    
    if not re.search(r'\d', password):
        return False, "Password must contain at least one digit"
    
    if not re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
        return False, "Password must contain at least one special character"
    
    return True, None


def generate_user_sub(email: str) -> str:
    """
    Generate a deterministic user_sub for local users.
    This replaces the Cognito user_sub for local authentication.
    
    Args:
        email: User email address
        
    Returns:
        Generated user_sub string
    """
    import hashlib
    import uuid
    
    # Create a deterministic but unique user_sub based on email
    # Use a namespace UUID to ensure uniqueness and determinism
    namespace = uuid.UUID('6ba7b810-9dad-11d1-80b4-00c04fd430c8')  # Standard namespace UUID
    user_uuid = uuid.uuid5(namespace, email.lower())
    
    return f"local-user-{user_uuid.hex[:16]}"


def is_strong_password(password: str) -> bool:
    """
    Quick check if password meets strength requirements.
    
    Args:
        password: Password to check
        
    Returns:
        True if password is strong, False otherwise
    """
    is_valid, _ = validate_password_strength(password)
    return is_valid
