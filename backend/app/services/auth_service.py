from typing import Any, Dict

from fastapi import HTTPException, status
from motor.motor_asyncio import AsyncIOMotorDatabase
from pymongo.errors import DuplicateKeyError

from app.core.security import create_access_token, hash_password, verify_password
from app.models.common import serialize_doc, utc_now
from app.schemas.auth import (
    TokenResponse,
    UserLoginRequest,
    UserRegisterRequest,
    UserResponse,
)


class AuthService:
    """Handles user registration, authentication, and token issuance."""

    def __init__(self, db: AsyncIOMotorDatabase) -> None:
        self.users = db["users"]

    async def register(self, payload: UserRegisterRequest) -> TokenResponse:
        email = payload.email.strip().lower()
        existing = await self.users.find_one({"email": email})
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists.",
            )

        user_doc: Dict[str, Any] = {
            "full_name": payload.full_name.strip(),
            "email": email,
            "hashed_password": hash_password(payload.password),
            "created_at": utc_now(),
        }

        try:
            result = await self.users.insert_one(user_doc)
        except DuplicateKeyError as exc:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists.",
            ) from exc

        user_id = str(result.inserted_id)
        token = create_access_token(subject=user_id)
        user_response = UserResponse(
            id=user_id,
            full_name=user_doc["full_name"],
            email=user_doc["email"],
            created_at=user_doc["created_at"],
        )
        return TokenResponse(access_token=token, user=user_response)

    async def login(self, payload: UserLoginRequest) -> TokenResponse:
        email = payload.email.strip().lower()
        user = await self.users.find_one({"email": email})
        if not user or not verify_password(payload.password, user["hashed_password"]):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password.",
            )

        serialized = serialize_doc(user)
        token = create_access_token(subject=serialized["id"])
        user_response = UserResponse(
            id=serialized["id"],
            full_name=serialized["full_name"],
            email=serialized["email"],
            created_at=serialized.get("created_at"),
        )
        return TokenResponse(access_token=token, user=user_response)

    @staticmethod
    def to_user_response(user: Dict[str, Any]) -> UserResponse:
        serialized = serialize_doc(user)
        return UserResponse(
            id=serialized["id"],
            full_name=serialized["full_name"],
            email=serialized["email"],
            created_at=serialized.get("created_at"),
        )
