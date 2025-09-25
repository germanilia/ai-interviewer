"""
Local authentication service for user registration and login without Cognito.
Handles password-based authentication with first-user-admin logic.
"""
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from app.core.logging_service import get_logger
from app.core.config_service import config_service
from app.utils.password_utils import hash_password, verify_password, validate_password_strength, generate_user_sub
from app.models.user import User, UserRole
from app.db import SessionLocal
import time

logger = get_logger(__name__)


class LocalAuthService:
    """
    Local authentication service that handles user registration and login
    without relying on external services like AWS Cognito.
    """

    def __init__(self):
        logger.info("Initialized Local Authentication Service")

    def _is_first_user(self, db: Session) -> bool:
        """
        Check if this would be the first user in the system.
        
        Args:
            db: Database session
            
        Returns:
            True if no users exist, False otherwise
        """
        user_count = db.query(User).count()
        return user_count == 0

    def _is_registration_allowed(self, db: Session) -> bool:
        """
        Check if new user registration is allowed.
        Registration is only allowed if no users exist (first user).
        
        Args:
            db: Database session
            
        Returns:
            True if registration is allowed, False otherwise
        """
        return self._is_first_user(db)

    async def sign_up(self, email: str, password: str, full_name: str = "") -> Dict[str, Any]:
        """
        Register a new user with local authentication.
        Only allows registration if this is the first user (who becomes admin).
        
        Args:
            email: User email address
            password: Plain text password
            full_name: User's full name (optional)
            
        Returns:
            Dictionary with user information
            
        Raises:
            Exception: If registration fails or is not allowed
        """
        db = SessionLocal()
        try:
            # Check if registration is allowed
            if not self._is_registration_allowed(db):
                raise Exception("Registration is closed. Only the first user can register.")

            # Check if user already exists
            existing_user = db.query(User).filter(User.email == email.lower()).first()
            if existing_user:
                raise Exception("Email already registered")

            # Validate password strength
            is_valid, error_message = validate_password_strength(password)
            if not is_valid:
                raise Exception(f"Password validation failed: {error_message}")

            # Hash the password
            password_hash = hash_password(password)

            # Generate user_sub for local user
            user_sub = generate_user_sub(email)

            # Determine role - first user becomes admin
            is_first_user = self._is_first_user(db)
            role = UserRole.ADMIN if is_first_user else UserRole.USER

            # Create user record
            user = User(
                username=email.lower(),  # Use email as username
                email=email.lower(),
                full_name=full_name,
                password_hash=password_hash,
                cognito_sub=user_sub,  # Reuse this field for local user_sub
                role=role,
                is_active=True
            )

            db.add(user)
            db.commit()
            db.refresh(user)

            logger.info(f"User {email} registered successfully as {'ADMIN' if is_first_user else 'USER'}")

            return {
                "user_sub": user_sub,
                "user_confirmed": True,
                "email": email.lower(),
                "username": email.lower(),
                "role": role.value,
                "is_first_user": is_first_user
            }

        except Exception as e:
            db.rollback()
            logger.error(f"Local sign up failed for {email}: {e}")
            raise Exception(f"Registration failed: {str(e)}")
        finally:
            db.close()

    async def sign_in(self, email: str, password: str) -> Dict[str, Any]:
        """
        Sign in a user with local authentication.
        
        Args:
            email: User email address
            password: Plain text password
            
        Returns:
            Dictionary with authentication tokens and user info
            
        Raises:
            Exception: If authentication fails
        """
        db = SessionLocal()
        try:
            # Find user by email
            user = db.query(User).filter(User.email == email.lower()).first()
            if not user:
                logger.error(f"Local auth: User {email} not found")
                raise Exception("Invalid credentials")

            # Check if user is active
            if not user.is_active:
                logger.error(f"Local auth: User {email} is inactive")
                raise Exception("Account is inactive")

            # Verify password
            if not user.password_hash:
                logger.error(f"Local auth: User {email} has no password hash (legacy user?)")
                raise Exception("Invalid credentials")

            if not verify_password(password, user.password_hash):
                logger.error(f"Local auth: Invalid password for {email}")
                raise Exception("Invalid credentials")

            # Generate local JWT tokens
            from app.core.jwt_utils import create_access_token
            
            timestamp = int(time.time())
            expires_in = 3600  # 1 hour

            # Create token payload
            token_payload = {
                "username": user.username,
                "user_sub": user.cognito_sub,  # Using cognito_sub field for local user_sub
                "email": user.email,
                "role": user.role.value,
                "exp": timestamp + expires_in
            }

            access_token = create_access_token(token_payload)
            
            # For simplicity, use the same token as ID token
            id_token = access_token

            logger.info(f"User {email} signed in successfully with local auth")

            return {
                "access_token": access_token,
                "id_token": id_token,
                "refresh_token": None,  # Not implementing refresh tokens for now
                "expires_in": expires_in,
                "email": user.email,
                "username": user.username,
                "user_sub": user.cognito_sub
            }

        except Exception as e:
            logger.error(f"Local sign in failed for {email}: {e}")
            raise Exception(f"Authentication failed: {str(e)}")
        finally:
            db.close()

    async def get_user_info(self, user_sub: str) -> Dict[str, Any]:
        """
        Get user information by user_sub.
        
        Args:
            user_sub: User subject identifier
            
        Returns:
            Dictionary with user information
            
        Raises:
            Exception: If user not found
        """
        db = SessionLocal()
        try:
            user = db.query(User).filter(User.cognito_sub == user_sub).first()
            if not user:
                raise Exception("User not found")

            return {
                "user_sub": user.cognito_sub,
                "email": user.email,
                "username": user.username,
                "name": user.full_name,
                "role": user.role.value,
                "is_active": user.is_active
            }

        except Exception as e:
            logger.error(f"Failed to get user info for {user_sub}: {e}")
            raise Exception(f"Failed to get user info: {str(e)}")
        finally:
            db.close()

    def user_exists(self, email: str) -> bool:
        """
        Check if user exists by email.
        
        Args:
            email: User email address
            
        Returns:
            True if user exists, False otherwise
        """
        db = SessionLocal()
        try:
            user = db.query(User).filter(User.email == email.lower()).first()
            return user is not None
        except Exception as e:
            logger.warning(f"Error checking if user exists: {e}")
            return False
        finally:
            db.close()


# Global instance
local_auth_service = LocalAuthService()
