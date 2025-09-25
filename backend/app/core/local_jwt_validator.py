"""
Local JWT validator for local authentication tokens.
Validates JWT tokens created by the local authentication service.
"""
from typing import Dict, Any
from app.core.logging_service import get_logger
from app.core.config_service import config_service
from app.schemas.auth import TokenData
from app.core.jwt_utils import verify_local_token

logger = get_logger(__name__)


class LocalJWTValidator:
    """
    JWT validator for local authentication tokens.
    Validates tokens created by the local authentication service.
    """

    def __init__(self):
        logger.info("Initialized Local JWT Validator")

    def validate_token(self, token: str) -> TokenData:
        """
        Validate a local JWT token and return TokenData.
        
        Args:
            token: JWT token to validate
            
        Returns:
            TokenData with user information
            
        Raises:
            Exception: If token is invalid
        """
        try:
            # Verify the token using local JWT utilities
            payload = verify_local_token(token)
            
            # Extract token data
            username = payload.get("username")
            user_sub = payload.get("user_sub")
            email = payload.get("email")
            
            if not username and not user_sub:
                raise Exception("Token missing required user identification")
            
            logger.debug(f"Local JWT: Successfully validated token for {email or username}")
            
            return TokenData(
                username=username,
                user_sub=user_sub,
                email=email
            )
            
        except Exception as e:
            logger.error(f"Local JWT validation failed: {e}")
            raise Exception("Invalid authentication token")

    def is_token_valid(self, token: str) -> bool:
        """
        Check if a token is valid without raising exceptions.
        
        Args:
            token: JWT token to check
            
        Returns:
            True if token is valid, False otherwise
        """
        try:
            self.validate_token(token)
            return True
        except:
            return False


# Global instance
local_jwt_validator = LocalJWTValidator()
