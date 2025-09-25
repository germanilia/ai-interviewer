#!/usr/bin/env python3
"""
Test script for local authentication system.
Tests the first-user-admin functionality and basic authentication flow.
"""
import asyncio
import os
import sys
from pathlib import Path

# Add the backend directory to the Python path
backend_dir = Path(__file__).parent
sys.path.insert(0, str(backend_dir))

# Set environment variables for local auth
os.environ["APP_ENV"] = "local"
os.environ["USE_LOCAL_AUTH"] = "true"
os.environ["USE_MOCK_COGNITO"] = "false"
os.environ["DATABASE_URL"] = "sqlite:///./test_local_auth.db"

from app.services.local_auth_service import LocalAuthService
from app.utils.password_utils import validate_password_strength
from app.core.config_service import config_service
from app.db import SessionLocal, engine, Base
from app.models.user import User, UserRole


async def test_password_utils():
    """Test password utilities"""
    print("Testing password utilities...")
    
    # Test password validation
    valid_password = "TestPassword123!"
    is_valid, error = validate_password_strength(valid_password)
    assert is_valid, f"Valid password failed validation: {error}"
    print("✓ Password validation works")
    
    # Test weak password
    weak_password = "weak"
    is_valid, error = validate_password_strength(weak_password)
    assert not is_valid, "Weak password should fail validation"
    print("✓ Weak password rejection works")
    
    from app.utils.password_utils import hash_password, verify_password
    
    # Test password hashing
    hashed = hash_password(valid_password)
    assert hashed != valid_password, "Password should be hashed"
    print("✓ Password hashing works")
    
    # Test password verification
    assert verify_password(valid_password, hashed), "Password verification should succeed"
    assert not verify_password("wrong", hashed), "Wrong password should fail verification"
    print("✓ Password verification works")


async def test_local_auth_service():
    """Test local authentication service"""
    print("\nTesting local authentication service...")
    
    # Create database tables
    Base.metadata.create_all(bind=engine)
    
    # Clear any existing users
    db = SessionLocal()
    try:
        db.query(User).delete()
        db.commit()
    finally:
        db.close()
    
    auth_service = LocalAuthService()
    
    # Test first user registration (should become admin)
    print("Testing first user registration...")
    first_user_response = await auth_service.sign_up(
        email="admin@test.com",
        password="AdminPassword123!",
        full_name="Test Admin"
    )
    
    assert first_user_response["is_first_user"], "First user should be marked as first user"
    assert first_user_response["role"] == "admin", "First user should be admin"
    print("✓ First user becomes admin")
    
    # Test second user registration (should fail)
    print("Testing second user registration (should fail)...")
    try:
        await auth_service.sign_up(
            email="user@test.com",
            password="UserPassword123!",
            full_name="Test User"
        )
        assert False, "Second user registration should fail"
    except Exception as e:
        assert "Registration is closed" in str(e), f"Unexpected error: {e}"
        print("✓ Second user registration properly rejected")
    
    # Test user login
    print("Testing user login...")
    login_response = await auth_service.sign_in(
        email="admin@test.com",
        password="AdminPassword123!"
    )
    
    assert "access_token" in login_response, "Login should return access token"
    assert login_response["email"] == "admin@test.com", "Login should return correct email"
    print("✓ User login works")
    
    # Test wrong password
    print("Testing wrong password...")
    try:
        await auth_service.sign_in(
            email="admin@test.com",
            password="WrongPassword123!"
        )
        assert False, "Wrong password should fail"
    except Exception as e:
        assert "Authentication failed" in str(e), f"Unexpected error: {e}"
        print("✓ Wrong password properly rejected")
    
    # Test user info retrieval
    print("Testing user info retrieval...")
    user_info = await auth_service.get_user_info(first_user_response["user_sub"])
    assert user_info["email"] == "admin@test.com", "User info should match"
    assert user_info["role"] == "admin", "User should be admin"
    print("✓ User info retrieval works")


async def test_jwt_tokens():
    """Test JWT token creation and validation"""
    print("\nTesting JWT tokens...")
    
    from app.core.jwt_utils import create_local_access_token, verify_local_token
    
    # Create a test token
    payload = {
        "username": "test@example.com",
        "user_sub": "local-user-12345",
        "email": "test@example.com",
        "role": "admin"
    }
    
    token = create_local_access_token(payload)
    assert token, "Token should be created"
    print("✓ JWT token creation works")
    
    # Verify the token
    decoded = verify_local_token(token)
    assert decoded["username"] == payload["username"], "Token should contain correct username"
    assert decoded["email"] == payload["email"], "Token should contain correct email"
    print("✓ JWT token verification works")
    
    # Test local JWT validator
    from app.core.local_jwt_validator import LocalJWTValidator
    validator = LocalJWTValidator()
    
    token_data = validator.validate_token(token)
    assert token_data.username == payload["username"], "Validator should return correct username"
    assert token_data.email == payload["email"], "Validator should return correct email"
    print("✓ Local JWT validator works")


async def main():
    """Run all tests"""
    print("Starting local authentication system tests...\n")
    
    try:
        await test_password_utils()
        await test_local_auth_service()
        await test_jwt_tokens()
        
        print("\n🎉 All tests passed! Local authentication system is working correctly.")
        print("\nTo use local authentication:")
        print("1. Set USE_LOCAL_AUTH=true in your environment")
        print("2. Make sure you have a proper secrets file with security.secret_key")
        print("3. The first user to register will become an administrator")
        print("4. No further registrations will be allowed after the first user")
        
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
    
    finally:
        # Clean up test database
        try:
            os.remove("test_local_auth.db")
        except:
            pass


if __name__ == "__main__":
    asyncio.run(main())
