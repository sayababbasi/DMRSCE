from datetime import datetime, timedelta
from fastapi import APIRouter, HTTPException, Depends, Header
from jose import JWTError, jwt
from pydantic import BaseModel, EmailStr
from sqlalchemy.orm import Session
from passlib.context import CryptContext
from app.core.config import get_settings
from app.db.postgres import get_db
from app.db.models import User

router = APIRouter(prefix="/api/auth", tags=["auth"])
settings = get_settings()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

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
    user = db.query(User).filter(User.username == payload.username).first()
    
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    if not user.is_active:
        raise HTTPException(status_code=401, detail="User account is inactive")
    
    if not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    expire = datetime.utcnow() + timedelta(
        minutes=settings.jwt_access_token_expire_minutes
    )
    token = jwt.encode(
        {
            "sub": user.username,
            "user_id": user.id,  # Add user ID to token
            "exp": expire,
        },
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )
    return TokenResponse(access_token=token)

def decode_token(token: str):
    try:
        return jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
        )
    except JWTError as exc:
        raise HTTPException(status_code=401, detail="Invalid token") from exc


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
    authorization: str = Header(None),
    db: Session = Depends(get_db)
):
    """Dependency to get current user from Authorization header"""
    if not authorization:
        return None
    
    try:
        # Extract token from "Bearer <token>"
        token = authorization.replace("Bearer ", "").strip()
        if not token:
            return None
        
        payload = decode_token(token)
        username = payload.get("sub")
        if not username:
            return None
        
        user = db.query(User).filter(User.username == username).first()
        return user
    except Exception:
        return None
