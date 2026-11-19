from pydantic import BaseModel, Field

from app.models.report import ReportCategory


class ReportCreate(BaseModel):
    category: ReportCategory
    title: str = Field(min_length=3, max_length=200)
    description: str = Field(min_length=5, max_length=4000)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)


class ReportModerate(BaseModel):
    status: str
    notes: str | None = None
