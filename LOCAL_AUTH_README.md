# Local Authentication System

This document explains how to use the local authentication system instead of AWS Cognito for user management.

## Overview

The local authentication system provides:
- Password-based user authentication without external dependencies
- First-user-admin functionality (first registered user becomes admin)
- Registration lockdown after first user
- Secure password hashing using bcrypt
- JWT token-based authentication
- Compatible with existing API endpoints

## Configuration

### 1. Environment Variables

Set the following environment variables to enable local authentication:

```bash
USE_LOCAL_AUTH=true
USE_MOCK_COGNITO=false
```

### 2. Environment File

Create or use `.env.local` file:

```bash
# Copy the provided .env.local file
cp backend/.env.local backend/.env
```

### 3. Secrets File

Create or use `secrets.local.yaml` file:

```bash
# Copy the provided secrets file
cp backend/secrets.local.yaml backend/secrets.yaml
```

**Important**: Change the `security.secret_key` in production!

## Database Migration

Run the database migration to add the password_hash field:

```bash
cd backend
# If using alembic directly:
alembic upgrade head

# Or if using Docker:
docker-compose exec backend alembic upgrade head
```

## Usage

### 1. First User Registration

The first user to register will automatically become an administrator:

```bash
curl -X POST "http://localhost:9000/api/v1/auth/signup" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "admin@yourcompany.com",
    "password": "SecurePassword123!",
    "full_name": "System Administrator"
  }'
```

Response:
```json
{
  "message": "User registered successfully as administrator. You can now sign in.",
  "user_sub": "local-user-abc123...",
  "user_confirmed": true,
  "role": "admin",
  "is_first_user": true
}
```

### 2. Check Registration Status

Check if registration is still open:

```bash
curl -X GET "http://localhost:9000/api/v1/auth/registration-status"
```

Response when open:
```json
{
  "registration_allowed": true,
  "message": "Registration is open. The first user will become an administrator.",
  "user_count": 0
}
```

Response when closed:
```json
{
  "registration_allowed": false,
  "message": "Registration is closed. Only the first user can register.",
  "user_count": 1
}
```

### 3. User Login

Login with email and password:

```bash
curl -X POST "http://localhost:9000/api/v1/auth/signin" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "admin@yourcompany.com",
    "password": "SecurePassword123!"
  }'
```

Response:
```json
{
  "access_token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
  "id_token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
  "refresh_token": null,
  "expires_in": 3600,
  "user": {
    "id": 1,
    "username": "admin@yourcompany.com",
    "email": "admin@yourcompany.com",
    "full_name": "System Administrator",
    "role": "admin",
    "is_active": true,
    "user_sub": "local-user-abc123..."
  }
}
```

### 4. Using Authentication Tokens

Use the access token in subsequent requests:

```bash
curl -X GET "http://localhost:9000/api/v1/users/me" \
  -H "Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9..."
```

## Password Requirements

Passwords must meet the following requirements:
- At least 8 characters long
- At most 128 characters long
- At least one uppercase letter
- At least one lowercase letter
- At least one digit
- At least one special character (!@#$%^&*(),.?":{}|<>)

## Security Features

1. **Password Hashing**: Uses bcrypt for secure password storage
2. **JWT Tokens**: Stateless authentication with configurable expiration
3. **First-User Admin**: Automatic admin role assignment for first user
4. **Registration Lockdown**: Prevents additional registrations after first user
5. **Input Validation**: Email format and password strength validation

## Testing

Run the test script to verify the system works:

```bash
cd backend
python test_local_auth.py
```

## Migration from Cognito

If you're migrating from Cognito:

1. **Backup your data**: Export user data from your current system
2. **Update configuration**: Switch to local authentication as described above
3. **Run migrations**: Apply database schema changes
4. **Register admin user**: Have your admin register as the first user
5. **Update client applications**: No API changes needed, same endpoints work

## Troubleshooting

### Common Issues

1. **"Registration is closed" error**: This is expected after the first user registers
2. **"Invalid credentials" error**: Check password requirements and ensure user exists
3. **Database errors**: Ensure migrations have been run and database is accessible
4. **Token validation errors**: Check that `security.secret_key` is properly configured

### Logs

Check application logs for detailed error information:
```bash
# If using Docker
docker-compose logs backend

# If running directly
tail -f backend/logs/app.log
```

## Production Considerations

1. **Change the secret key**: Use a strong, unique secret key in production
2. **Use HTTPS**: Always use HTTPS in production for token security
3. **Database security**: Ensure your database is properly secured
4. **Backup strategy**: Implement regular database backups
5. **Monitor access**: Set up logging and monitoring for authentication events

## API Compatibility

The local authentication system is fully compatible with existing API endpoints:
- `/auth/signup` - User registration
- `/auth/signin` - User login
- `/auth/registration-status` - Check registration status (new endpoint)
- All protected endpoints work the same way with JWT tokens

No changes are needed in client applications when switching from Cognito to local authentication.
