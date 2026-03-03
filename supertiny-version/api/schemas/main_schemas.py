from pydantic import BaseModel


class WelcomeResponse(BaseModel):
    message: str
    version: str


class HealthResponse(BaseModel):
    status: str
    version: str
