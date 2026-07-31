from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str = Field(..., examples=["ok"])
    service: str
    version: str
    environment: str


class DatabaseHealthResponse(BaseModel):
    status: str = Field(..., examples=["ok", "error"])
    database: str = Field(..., examples=["connected", "disconnected"])
    detail: str | None = None
