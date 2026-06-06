from datetime import datetime, timedelta, timezone
from typing import Optional
import jwt
from fastapi import Header, HTTPException, status
from passlib.context import CryptContext

# 1. 安全配置：這把私鑰是後端的最高機密，絕對不能外洩！
SECRET_KEY = "SUPER_SECRET_KEY_FOR_PROJECT_CONFIDENTIALITY_RAG"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30  # Token 有效期 30 分鐘

# 2. 初始化密碼雜湊工具
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# 建立一個簡單的「虛擬用戶密碼庫」（真實場景會存資料庫，這裡用雜湊後的密碼做範例）
# 明文密碼統一設為 "password123"
USER_DB = {
    "alice": pwd_context.hash("password123"),
    "bob": pwd_context.hash("password123"),
    "peter": pwd_context.hash("password123")
}


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """校驗輸入的明文密碼與資料庫的雜湊密碼是否相符"""
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """核心功能：為成功登入的用戶，頒發無法偽造的加密 JWT Token"""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)

    # 寫入過期時間
    to_encode.update({"exp": expire})
    # 用私鑰與 HS256 演算法進行加密簽名
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


def get_current_user_from_token(authorization: str = Header(..., description="JWT 認證令牌")) -> str:
    """🛡️ 終極安檢中间件：解密 Token 並驗證真偽，抓出目前到底是哪個工程師在提問"""
    if not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="認證格式錯誤，必須使用 Bearer JWT_TOKEN"
        )

    token = authorization.split(" ")[1]

    try:
        # 用同一把私鑰進行解密，如果 Token 遭到黑客篡改，這裡會直接拋出異常！
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise HTTPException(status_code=401, detail="Token 內容無效")
        return username
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token 已過期，請重新登入")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="無效或偽造的 Token，拒絕訪問")
