from pydantic import BaseModel, EmailStr, ConfigDict
from typing import List, Optional
from datetime import datetime


class UserProfileBase(BaseModel):
    full_name: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None


class UserProfileOut(UserProfileBase):
    id: int
    model_config = ConfigDict(from_attributes=True)


class UserCreate(BaseModel):
    email: EmailStr
    username: str
    password: str
    profile: Optional[UserProfileBase] = None


class UserOut(BaseModel):
    id: int
    email: EmailStr
    username: str
    is_active: bool
    profile: Optional[UserProfileOut] = None
    orders: List["OrderOut"] = []
    model_config = ConfigDict(from_attributes=True)


class OrderItemOut(BaseModel):
    id: int
    product_id: int
    quantity: int
    price: float
    model_config = ConfigDict(from_attributes=True)


class OrderOut(BaseModel):
    id: int
    total_amount: float
    status: str
    created_at: datetime
    items: List[OrderItemOut] = []
    model_config = ConfigDict(from_attributes=True)


class TagOut(BaseModel):
    id: int
    name: str
    model_config = ConfigDict(from_attributes=True)


class ProductCreate(BaseModel):
    name: str
    description: Optional[str] = None
    price: float
    stock: int
    tag_names: List[str] = []


class ProductOut(BaseModel):
    id: int
    name: str
    description: Optional[str]
    price: float
    stock: int
    tags: List[TagOut] = []
    model_config = ConfigDict(from_attributes=True)

class GolferProfileOut(BaseModel):
    id: int
    full_name: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    model_config = ConfigDict(from_attributes=True)

class RoundOut(BaseModel):
    id: int
    date: datetime
    score: int
    course_name: str
    model_config = ConfigDict(from_attributes=True)

class GolferOut(BaseModel):
    id: int
    email: str
    username: str
    is_active: bool
    profile: Optional["GolferProfileOut"] = None
    rounds: List["RoundOut"] = []
    model_config = ConfigDict(from_attributes=True)

class CourseOut(BaseModel):
    id: int
    name: str
    location: Optional[str] = None
    par: int
    model_config = ConfigDict(from_attributes=True)

class RoundCreate(BaseModel):
    golfer_id: int
    course_id: int
    date: datetime
    score: int
    model_config = ConfigDict(from_attributes=True)

class CourseCreate(BaseModel):
    name: str
    location: Optional[str] = None
    par: int
    model_config = ConfigDict(from_attributes=True)

class GolferCreate(BaseModel):
    email: EmailStr
    username: str
    password: str
    profile: Optional[GolferProfileOut] = None
    model_config = ConfigDict(from_attributes=True)

class RoundUpdate(BaseModel):
    date: Optional[datetime] = None
    score: Optional[int] = None
    model_config = ConfigDict(from_attributes=True)