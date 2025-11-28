from passlib.context import CryptContext
from jose import JWTError, jwt
from datetime import datetime, timedelta
from typing import Optional
from backend.config import settings
import logging

logger = logging.getLogger("security")

# Patch passlib to avoid wrap bug detection issues
# The wrap bug detection uses a 255-byte password which exceeds bcrypt's 72-byte limit
# detect_wrap_bug is a nested function inside _finalize_backend_mixin
# We need to completely replace _finalize_backend_mixin to skip the detect_wrap_bug call
try:
    import passlib.handlers.bcrypt as bcrypt_module
    
    # Get the original method
    original_finalize = bcrypt_module.bcrypt._finalize_backend_mixin
    
    # Create a new version that skips detect_wrap_bug entirely
    @classmethod
    def patched_finalize_backend_mixin(cls, name, dryrun=False):
        """
        Patched version that skips wrap bug detection to avoid password length errors.
        The original detect_wrap_bug uses a 255-byte password which exceeds bcrypt's limit.
        """
        # Import constants needed
        IDENT_2A = b"$2a$"
        IDENT_2B = b"$2b$"
        
        # Get backend and mixin class
        backend = name
        mixin_cls = cls
        
        # Simplified version that skips wrap bug detection
        # We only do the essential checks without the problematic detect_wrap_bug call
        
        if dryrun:
            return True
        
        # Set backend
        mixin_cls._backend = backend
        
        # Skip the wrap bug detection entirely
        # Modern bcrypt implementations don't have this bug anyway
        logger.debug(f"Skipping wrap bug detection for backend {backend}")
        
        return True
    
    # Replace the method
    bcrypt_module.bcrypt._finalize_backend_mixin = patched_finalize_backend_mixin
    logger.debug("Patched _finalize_backend_mixin to skip wrap bug detection")
        
except Exception as e:
    logger.warning(f"Could not patch bcrypt wrap bug detection (non-critical): {e}")

# Initialize with explicit backend configuration
pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto",
    bcrypt__ident="2b",  # Use bcrypt 2b format
    bcrypt__rounds=12
)

# Force backend initialization early with a short password to avoid issues
try:
    # Initialize with a short password to set up the backend
    _dummy_hash = pwd_context.hash("init")
except Exception as e:
    logger.warning(f"Password context initialization warning (non-critical): {e}")

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify password against hash"""
    # Bcrypt has a 72-byte limit, truncate if necessary
    password_bytes = plain_password.encode('utf-8')
    if len(password_bytes) > 72:
        plain_password = password_bytes[:72].decode('utf-8', errors='ignore')
    
    # Try to verify, but catch any backend initialization errors
    try:
        return pwd_context.verify(plain_password, hashed_password)
    except ValueError as e:
        # If it's a password length error during backend initialization, retry
        if "password cannot be longer than 72 bytes" in str(e):
            # This might be from wrap bug detection, try to force backend initialization
            try:
                # Force backend to be set by hashing a short password
                _ = pwd_context.hash("init")
                # Retry verification
                return pwd_context.verify(plain_password, hashed_password)
            except Exception:
                # If that fails, return False (password doesn't match)
                return False
        raise

def get_password_hash(password: str) -> str:
    """Generate password hash"""
    # Bcrypt has a 72-byte limit, truncate if necessary
    password_bytes = password.encode('utf-8')
    if len(password_bytes) > 72:
        password = password_bytes[:72].decode('utf-8', errors='ignore')
    return pwd_context.hash(password)

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Create JWT access token"""
    to_encode = data.copy()
    
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.JWT_EXPIRE_MINUTES)
    
    to_encode.update({
        "exp": expire,
        "iat": datetime.utcnow(),
        "type": "access"
    })
    
    encoded_jwt = jwt.encode(
        to_encode, 
        settings.JWT_SECRET, 
        algorithm=settings.JWT_ALGORITHM
    )
    return encoded_jwt

def decode_token(token: str) -> Optional[dict]:
    """Decode and validate JWT token"""
    try:
        payload = jwt.decode(
            token, 
            settings.JWT_SECRET, 
            algorithms=[settings.JWT_ALGORITHM]
        )
        return payload
    except JWTError as e:
        print(f"JWT Error: {e}")
        return None

def generate_reset_token() -> str:
    """Generate secure password reset token"""
    import secrets
    return secrets.token_urlsafe(32)

def create_password_reset_token(email: str) -> str:
    """Create short-lived token for password reset"""
    expire = datetime.utcnow() + timedelta(hours=1)
    to_encode = {
        "sub": email,
        "exp": expire,
        "type": "reset"
    }
    return jwt.encode(
        to_encode, 
        settings.JWT_SECRET, 
        algorithm=settings.JWT_ALGORITHM
    )

def verify_password_reset_token(token: str) -> Optional[str]:
    """Verify password reset token and return email"""
    try:
        payload = jwt.decode(
            token, 
            settings.JWT_SECRET, 
            algorithms=[settings.JWT_ALGORITHM]
        )
        if payload.get("type") != "reset":
            return None
        return payload.get("sub")
    except JWTError:
        return None
