from uuid import UUID

from pydantic import BaseModel, Field, field_validator


class DemoLoginRequest(BaseModel):
    # Plain str — EmailStr rejects .local special-use domains used for demo.
    # Min length enforced in route (demo password "demo" exempt when allowed).
    email: str = Field(min_length=3, max_length=320)
    password: str = Field(min_length=1, max_length=200)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        email = value.strip().lower()
        if "@" not in email or "." not in email.split("@", 1)[-1]:
            raise ValueError("Invalid email format")
        return email


class DemoLoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int = Field(description="Access token lifetime in seconds")
    email: str
    role: str
    user_id: UUID
    organization_id: UUID
    organization_name: str
    full_name: str
    message: str


class MeResponse(BaseModel):
    user_id: UUID
    email: str
    full_name: str
    role: str
    organization_id: UUID
    organization_name: str


class RefreshResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
