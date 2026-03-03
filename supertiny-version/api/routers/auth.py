from fastapi import APIRouter, Depends, HTTPException, status
from fastapi_limiter.depends import RateLimiter

from api.config import (
    ACCESS_TOKEN_EXPIRE_MINUTES,
    DEFAULT_RL,
    SCOPE_IMPLICATIONS,
    SCOPES,
)
from api.logging_config import get_logger
from api.schemas.auth_schemas import ScopesResponse, TokenResponse
from api.security.auth import (
    authenticate_user,
    create_access_token,
    validate_credentials,
)

logger = get_logger("webpredictor.auth")

router = APIRouter(
    prefix="/auth",
    tags=["auth"],
    dependencies=[
        Depends(RateLimiter(times=DEFAULT_RL[0], seconds=DEFAULT_RL[1])),
    ],
)


@router.post("/login", response_model=TokenResponse, summary="Obtain JWT access token")
def login(creds=Depends(validate_credentials)):
    username, password, scopes = creds
    
    logger.info(
        "Login attempt",
        extra={
            "username": username,
            "requested_scopes": scopes,
        }
    )

    user = authenticate_user(username, password)
    if not user:
        logger.warning(
            "Login failed - Invalid credentials",
            extra={
                "username": username,
                "reason": "Invalid credentials",
            }
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials"
        )

    granted_scopes: list[str] = []
    for scope in scopes:
        # First validate that the scope exists in SCOPES
        if scope not in SCOPES:
            logger.warning(
                "Login failed - Invalid scope",
                extra={
                    "username": username,
                    "invalid_scope": scope,
                }
            )
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid scope '{scope}'. Valid scopes: {', '.join(SCOPES.keys())}",
            )
        # Then validate that the user has permission for this scope
        if scope == user.role or scope in SCOPE_IMPLICATIONS.get(user.role, []):
            granted_scopes.append(scope)
        else:
            logger.warning(
                "Login failed - Insufficient role for scope",
                extra={
                    "username": username,
                    "user_role": user.role,
                    "requested_scope": scope,
                }
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Insufficient role for '{scope}' scope",
            )
    if len(granted_scopes) == 0:
        granted_scopes.append(user.role)

    token = create_access_token(username, scopes=granted_scopes)
    
    logger.info(
        "Login successful",
        extra={
            "username": username,
            "user_role": user.role,
            "granted_scopes": granted_scopes,
        }
    )
    
    return TokenResponse(
        access_token=token,
        expires_minutes=ACCESS_TOKEN_EXPIRE_MINUTES,
        scopes=granted_scopes,
    )


@router.get("/scopes", response_model=ScopesResponse, summary="Available scopes")
def get_scopes():
    return ScopesResponse(scopes=SCOPES)
