from pydantic import BaseModel, Field


class SessionStartRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)


class SessionStartResponse(BaseModel):
    session_id: str
