from pydantic import BaseModel
from typing import Optional


class Course(BaseModel):
    id: int
    name: str
    duration: str
    lecturer: str


class CourseCreate(BaseModel):
    name: str
    duration: str
    lecturer: str


class CourseUpdate(BaseModel):
    name: Optional[str] = None
    duration: Optional[str] = None
    lecturer: Optional[str] = None
