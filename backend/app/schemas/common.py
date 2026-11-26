from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
    service: str
    version: str


class ComingSoonResponse(BaseModel):
    status: str = "coming_soon"
    feature: str
    message: str
