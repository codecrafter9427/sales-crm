from pydantic import BaseModel, EmailStr, Field


class DemoLoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1)


class DemoLoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    email: EmailStr
    role: str
    message: str
