from fastapi import APIRouter, HTTPException, status, Depends
import logging
import time
from backend.models import UserCreate, UserLogin, UserResponse, Token
from backend.database import db
from backend.utils import get_password_hash, verify_password, create_access_token
from backend.middleware.auth import get_current_user

router = APIRouter()
logger = logging.getLogger("auth")

@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(user: UserCreate):
    t0 = time.perf_counter()
    logger.info(f"register_attempt email={user.email}")
    
    # Validate password length (bcrypt limit is 72 bytes)
    password_bytes = user.password.encode('utf-8')
    if len(password_bytes) > 72:
        logger.warning(f"register_fail email={user.email} reason=password_too_long")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Mật khẩu quá dài. Vui lòng sử dụng mật khẩu ngắn hơn 72 ký tự."
        )
    
    existing = await db.fetch_one("SELECT id FROM users WHERE email = ?", [user.email])
    if existing:
        logger.warning(f"register_conflict email={user.email}")
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email này đã được đăng ký. Vui lòng sử dụng email khác hoặc đăng nhập."
        )
    
    try:
        password_hash = get_password_hash(user.password)
    except ValueError as e:
        error_msg = str(e)
        if "password cannot be longer than 72 bytes" in error_msg:
            logger.warning(f"register_fail email={user.email} reason=password_too_long")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Mật khẩu quá dài. Vui lòng sử dụng mật khẩu ngắn hơn 72 ký tự."
            )
        logger.error(f"register_fail email={user.email} reason=hash_error error={error_msg}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Không thể tạo mật khẩu. Vui lòng thử lại sau."
        )
    except Exception as e:
        logger.error(f"register_fail email={user.email} reason=unknown_error error={str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Đã xảy ra lỗi khi đăng ký. Vui lòng thử lại sau."
        )
    # Attempt primary insert with phone; fallback if legacy schema requires dateofbirth
    try:
        try:
            user_id = await db.insert(
                "INSERT INTO users (fullname, email, phone, password_hash, role, is_active) VALUES (?, ?, ?, ?, 'student', 1)",
                [user.fullname, user.email, user.phone, password_hash]
            )
        except Exception as e1:
            logger.warning(f"register_insert_fallback1 email={user.email} error={str(e1)}")
            try:
                user_id = await db.insert(
                    "INSERT INTO users (fullname, email, dateofbirth, phone, password_hash, role, is_active) VALUES (?, ?, ?, ?, ?, 'student', 1)",
                    [user.fullname, user.email, "", user.phone, password_hash]
                )
            except Exception as e2:
                logger.warning(f"register_insert_fallback2 email={user.email} error={str(e2)}")
                user_id = await db.insert(
                    "INSERT INTO users (fullname, email, dateofbirth, password_hash, is_active) VALUES (?, ?, ?, ?, 1)",
                    [user.fullname, user.email, "", password_hash]
                )
    except Exception as e:
        logger.error(f"register_fail email={user.email} reason=db_insert_error error={str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Không thể tạo tài khoản. Vui lòng thử lại sau."
        )
    created = await db.fetch_one(
        "SELECT id, fullname, email, phone, role, is_active, created_at FROM users WHERE id = ?",
        [user_id]
    )
    latency_ms = int((time.perf_counter() - t0) * 1000)
    logger.info(f"register_success email={user.email} user_id={user_id} latency_ms={latency_ms}")
    return created

@router.post("/login", response_model=Token)
async def login(credentials: UserLogin):
    t0 = time.perf_counter()
    logger.info(f"login_attempt email={credentials.email}")
    user = await db.fetch_one(
        "SELECT id, email, password_hash, role, is_active FROM users WHERE email = ?",
        [credentials.email]
    )
    if not user or not user.get("is_active"):
        latency_ms = int((time.perf_counter() - t0) * 1000)
        logger.warning(f"login_fail email={credentials.email} reason=not_found_or_inactive latency_ms={latency_ms}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email hoặc mật khẩu không đúng. Vui lòng kiểm tra lại."
        )
    if not verify_password(credentials.password, user["password_hash"]):
        latency_ms = int((time.perf_counter() - t0) * 1000)
        logger.warning(f"login_fail email={credentials.email} reason=wrong_password latency_ms={latency_ms}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email hoặc mật khẩu không đúng. Vui lòng kiểm tra lại."
        )
    token = create_access_token({"sub": user["email"], "uid": user["id"]})
    latency_ms = int((time.perf_counter() - t0) * 1000)
    logger.info(f"login_success email={credentials.email} user_id={user['id']} latency_ms={latency_ms}")
    return {"access_token": token, "token_type": "bearer"}

@router.post("/recover")
async def recover(email: str):
    return {"message": "Recovery link sent to email"}

@router.post("/logout")
async def logout(current_user: dict = Depends(get_current_user)):
    """Logout endpoint - currently just returns success (token invalidation handled client-side)"""
    logger.info(f"logout_success user_id={current_user.get('id')} email={current_user.get('email')}")
    return {"message": "Đăng xuất thành công"}
