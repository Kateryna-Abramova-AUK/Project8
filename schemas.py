from pydantic import BaseModel, EmailStr
from typing import List, Optional
from datetime import datetime

class GolferProfileBase(BaseModel):
    full_name: Optional[str] = None
    phone: Optional[str] = None
    handicap: Optional[float] = 0.0
    home_course: Optional[str] = None

class GolferProfileOut(GolferProfileBase):
    id: int

    class Config:
        from_attributes = True

class GolferCreate(BaseModel):
    email: EmailStr
    username: str
    password: str
    profile: Optional[GolferProfileBase] = None

class GolferOut(BaseModel):
    id: int
    email: EmailStr
    username: str
    is_active: bool
    profile: Optional[GolferProfileOut] = None
    rounds: List["RoundOut"] = []

    class Config:
        from_attributes = True

class RoundOut(BaseModel):
    id: int
    course_id: int
    score: int
    par: int
    date_played: datetime
    course: Optional["CourseOut"] = None

    class Config:
        from_attributes = True

class FacilityOut(BaseModel):
    id: int
    name: str
    facility_type: str

    class Config:
        from_attributes = True

class CourseOut(BaseModel):
    id: int
    name: str
    location: str
    par: int
    yardage: Optional[int] = None
    facilities: List[FacilityOut] = []

    class Config:
        from_attributes = True

class CourseCreate(BaseModel):
    name: str
    location: str
    par: int = 72
    yardage: Optional[int] = None
    facility_names: List[str] = []

class RoundCreate(BaseModel):
    golfer_id: int
    course_id: int
    score: int
    par: int = 72
    date_played: Optional[datetime] = None

class RoundUpdate(BaseModel):
    score: Optional[int] = None
    par: Optional[int] = None
    date_played: Optional[datetime] = None