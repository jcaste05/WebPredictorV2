import os
from datetime import timedelta

# JWT settings
SECRET_KEY = os.getenv("API_HOST_SECRET_KEY")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 15


def access_token_timedelta() -> timedelta:
    return timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)


# Rate limiting
IP_KEY_SALT = os.getenv("IP_KEY_SALT")
REDIS_URL = os.getenv("REDIS_URL")
DEFAULT_RL = (10, 60)  # 10 requests per 60 seconds

# Scopes
SCOPES: dict[str, str] = {
    "admin": "Administrative privileged operations",
    "client": "Client operations",
}
SCOPE_IMPLICATIONS: dict[str, set[str]] = {
    "admin": {"client"},
}
