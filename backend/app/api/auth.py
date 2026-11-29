
from datetime import datetime, timedelta
from fastapi import APIRouter, HTTPException, Depends, Header, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError, jwt
from pydantic import BaseModel, EmailStr
from sqlalchemy.orm import Session
from passlib.context import CryptContext
from typing import Optional
from app.core.config import get_settings
from app.db.postgres import get_db
from app.db.models import User

router = APIRouter(prefix="/api/auth", tags=["auth"])
settings = get_settings()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# HTTPBearer for Swagger UI compatibility
# auto_error=False allows us to handle missing tokens manually
security = HTTPBearer(auto_error=False, bearerFormat="JWT")

class LoginRequest(BaseModel):
    username: str
    password: str

class SignupRequest(BaseModel):
    username: str
    email: EmailStr
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"

class SignupResponse(BaseModel):
    message: str
    username: str
    email: str

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password: str) -> str:
    if not password:
        raise ValueError("Password cannot be empty")
    
    password_bytes = password.encode('utf-8')
    if len(password_bytes) > 72:
        raise HTTPException(
            status_code=400,
            detail="Password cannot be longer than 72 bytes. Please use a shorter password."
        )
    
    try:
        return pwd_context.hash(password)
    except ValueError as e:
        if "72 bytes" in str(e):
            raise HTTPException(
                status_code=400,
                detail="Password cannot be longer than 72 bytes. Please use a shorter password."
            )
        raise HTTPException(status_code=500, detail=f"Password hashing failed: {str(e)}")

@router.post("/signup", response_model=SignupResponse)
async def signup(payload: SignupRequest, db: Session = Depends(get_db)):
    existing_user = db.query(User).filter(User.username == payload.username).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="Username already registered")
    
    existing_email = db.query(User).filter(User.email == payload.email).first()
    if existing_email:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    try:
        hashed_password = get_password_hash(payload.password)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Password hashing error: {str(e)}")
    new_user = User(
        username=payload.username,
        email=payload.email,
        hashed_password=hashed_password,
        is_active=True,
        is_admin=False
    )
    
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    
    return SignupResponse(
        message="User registered successfully",
        username=new_user.username,
        email=new_user.email
    )

@router.post("/login", response_model=TokenResponse)
async def login(payload: LoginRequest, db: Session = Depends(get_db)):
    """Login endpoint - returns JWT token in response body. Frontend will save it in cookies and send via Authorization header."""
    user = db.query(User).filter(User.username == payload.username).first()
    
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    if not user.is_active:
        raise HTTPException(status_code=401, detail="User account is inactive")
    
    if not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    now = datetime.utcnow()
    expire = now + timedelta(
        minutes=settings.jwt_access_token_expire_minutes
    )
    
    from app.core.utils import get_logger
    auth_logger = get_logger(__name__)
    auth_logger.info(
        f"Generating token for user {user.username}. "
        f"Current time: {now.isoformat()}, "
        f"Expires in {settings.jwt_access_token_expire_minutes} minutes at {expire.isoformat()}"
    )
    auth_logger.info(f"Using JWT secret key length: {len(settings.jwt_secret_key)}, algorithm: {settings.jwt_algorithm}")
    
    token = jwt.encode(
        {
            "sub": user.username,
            "user_id": user.id,
            "iat": int(now.timestamp()),
            "exp": int(expire.timestamp()),
        },
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )
    
    auth_logger.info(f"Token generated for user {user.username}. Token length: {len(token)}. Token will be sent in response body.")
    
    # Return token in response body only - frontend will save it in cookies and send via Authorization header
    return TokenResponse(access_token=token)

@router.post("/logout")
async def logout():
    """Logout endpoint - frontend will clear cookies on client side"""
    return {"message": "Logged out successfully"}


def decode_token(token: str):
    from app.core.utils import get_logger
    decode_logger = get_logger(__name__)
    
    try:
        if not token or not token.strip():
            decode_logger.error("Empty token provided")
            raise HTTPException(status_code=401, detail="Empty token")
        
        token_clean = token.strip()
        decode_logger.debug(f"Attempting to decode token. Token length: {len(token_clean)}")
        decode_logger.debug(f"Using JWT secret key length: {len(settings.jwt_secret_key)}, algorithm: {settings.jwt_algorithm}")
        
        try:
            # Directly decode and verify signature - jose library handles expiration check
            decode_logger.debug("Decoding and verifying token signature")
            payload = jwt.decode(
                token_clean,
                settings.jwt_secret_key,
                algorithms=[settings.jwt_algorithm],
                options={"verify_exp": True, "verify_signature": True, "leeway": 60}  # 60 seconds leeway for clock skew
            )
            decode_logger.debug(f"Token decoded successfully. Username: {payload.get('sub')}")
            return payload
            
        except jwt.ExpiredSignatureError as e:
            decode_logger.error(f"Token expired: {str(e)}")
            raise HTTPException(status_code=401, detail="Token expired. Please login again.") from e
        except jwt.InvalidTokenError as exc:
            decode_logger.error(f"Invalid token error: {type(exc).__name__}: {str(exc)}")
            # Check if it's a signature error
            if "signature" in str(exc).lower() or "verification" in str(exc).lower():
                decode_logger.error(f"This usually means JWT secret key mismatch. Secret key length: {len(settings.jwt_secret_key)}")
            raise HTTPException(status_code=401, detail=f"Invalid token: {str(exc)}") from exc
        except JWTError as exc:
            decode_logger.error(f"JWT error: {type(exc).__name__}: {str(exc)}")
            raise HTTPException(status_code=401, detail=f"Token decode failed: {str(exc)}") from exc
            
    except HTTPException:
        raise
    except Exception as exc:
        decode_logger.error(f"Unexpected error during token decode: {type(exc).__name__}: {str(exc)}")
        import traceback
        decode_logger.error(f"Traceback: {traceback.format_exc()}")
        raise HTTPException(status_code=401, detail=f"Token decode error: {str(exc)}") from exc


def get_current_user(token: str = None, db: Session = None):
    """Get current user from token"""
    from fastapi import Depends, Header
    from app.db.postgres import get_db
    
    if not token:
        return None
    
    try:
        payload = decode_token(token)
        username = payload.get("sub")
        if not username:
            return None
        
        if not db:
            return None
        
        user = db.query(User).filter(User.username == username).first()
        return user
    except Exception:
        return None


def get_current_user_dependency(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Authentication dependency for all protected routes.
    Supports both Swagger UI (HTTPBearer) and manual Authorization header.
    
    Token format:
    - Option 1: Bearer <token> (recommended for Swagger UI)
    - Option 2: <token> (without Bearer prefix)
    
    Example: eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
    """
    from app.core.utils import get_logger
    auth_logger = get_logger(__name__)
    
    token = None
    token_source = None
    
    # Log all headers for debugging
    if request:
        all_headers = dict(request.headers)
        auth_logger.debug(f"All request headers keys: {list(all_headers.keys())}")
        if 'authorization' in all_headers or 'Authorization' in all_headers:
            auth_header_value = all_headers.get('authorization') or all_headers.get('Authorization')
            auth_logger.debug(f"Authorization header found: {auth_header_value[:50] if auth_header_value else 'None'}...")
    
    # Priority 1: Check HTTPBearer (for Swagger UI)
    if credentials and credentials.credentials:
        token = credentials.credentials
        token_source = "HTTPBearer (Swagger UI)"
        auth_logger.debug(f"Token found via HTTPBearer (length: {len(token) if token else 0})")
    
    # Priority 2: Check request headers directly (fallback for frontend and manual calls)
    if not token and request:
        auth_header_value = request.headers.get('authorization') or request.headers.get('Authorization')
        if auth_header_value:
            auth_header = auth_header_value.strip()
            # Handle both "Bearer <token>" and "<token>" formats
            if auth_header.startswith("Bearer ") or auth_header.startswith("bearer "):
                token = auth_header.replace("Bearer ", "").replace("bearer ", "").strip()
            else:
                token = auth_header.strip()
                token_source = "Request headers (direct)"
                auth_logger.debug(f"Token found in request headers directly (length: {len(token) if token else 0})")
    
    # Log if no token found
    if not token:
        auth_logger.warning("No token found - checked HTTPBearer and request headers directly")
        auth_logger.warning(f"HTTPBearer credentials: {credentials is not None if credentials else None}")
    
    if not token:
        raise HTTPException(
            status_code=401, 
            detail="Authentication required. Please login at /api/auth/login and provide token in Authorization header: Bearer <token>"
        )
    
    if not token.strip():
        auth_logger.warning("Token is empty or whitespace only")
        raise HTTPException(status_code=401, detail="Invalid token: token is empty")
    
    try:
        auth_logger.debug(f"Attempting to decode token from {token_source}")
        payload = decode_token(token)
        
        if not payload:
            auth_logger.warning("decode_token returned None or empty payload")
            raise HTTPException(status_code=401, detail="Invalid token: could not decode")
        
        username = payload.get("sub")
        if not username:
            auth_logger.warning(f"No 'sub' field in token payload. Available keys: {list(payload.keys())}")
            raise HTTPException(status_code=401, detail="Invalid token: missing user information")
        
        user = db.query(User).filter(User.username == username).first()
        if not user:
            auth_logger.warning(f"User not found in database for username: {username}")
            raise HTTPException(status_code=401, detail="User not found")
        
        if not user.is_active:
            auth_logger.warning(f"User {username} is inactive")
            raise HTTPException(status_code=401, detail="User account is inactive")
        
        auth_logger.debug(f"Successfully authenticated user: {username} (ID: {user.id})")
        return user
        
    except HTTPException as http_exc:
        auth_logger.error(f"HTTPException during authentication: {http_exc.status_code} - {http_exc.detail}")
        raise
    except Exception as exc:
        auth_logger.error(f"Unexpected authentication error: {type(exc).__name__}: {str(exc)}")
        import traceback
        auth_logger.error(f"Traceback: {traceback.format_exc()}")
        raise HTTPException(status_code=401, detail=f"Authentication failed: {str(exc)}") from exc


@router.get("/me")
async def get_me(current_user: User = Depends(get_current_user_dependency)):
    """Get current authenticated user details"""
    return {
        "username": current_user.username,
        "email": current_user.email,
        "id": current_user.id,
        "is_active": current_user.is_active,
        "is_admin": current_user.is_admin
    }
