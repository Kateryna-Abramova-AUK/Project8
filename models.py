from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey, Table
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from database import Base

# Many-to-Many association table: Course ↔ Facility
course_facility_association = Table(
    'course_facilities',
    Base.metadata,
    Column('course_id', Integer, ForeignKey('courses.id'), primary_key=True),
    Column('facility_id', Integer, ForeignKey('facilities.id'), primary_key=True)
)

class Golfer(Base):
    __tablename__ = "golfers"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    username = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    is_active = Column(Boolean, default=True)
    archived = Column(Boolean, default=False)

    # One-to-One relationship with GolferProfile
    profile = relationship("GolferProfile", back_populates="golfer", uselist=False, cascade="all, delete-orphan")
    
    # One-to-Many relationship with Round
    rounds = relationship("Round", back_populates="golfer", cascade="all, delete-orphan")

class GolferProfile(Base):
    __tablename__ = "golfer_profiles"

    id = Column(Integer, primary_key=True, index=True)
    golfer_id = Column(Integer, ForeignKey("golfers.id"), unique=True, nullable=False)
    full_name = Column(String)
    phone = Column(String)
    handicap = Column(Float, default=0.0)
    home_course = Column(String)

    # One-to-One relationship with Golfer
    golfer = relationship("Golfer", back_populates="profile")

class Round(Base):
    __tablename__ = "rounds"

    id = Column(Integer, primary_key=True, index=True)
    golfer_id = Column(Integer, ForeignKey("golfers.id"), nullable=False)
    course_id = Column(Integer, ForeignKey("courses.id"), nullable=False)
    score = Column(Integer, nullable=False)
    par = Column(Integer, default=72)
    date_played = Column(DateTime(timezone=True), server_default=func.now())
    archived = Column(Boolean, default=False)

    # One-to-Many relationship with Golfer
    golfer = relationship("Golfer", back_populates="rounds")
    
    # Many-to-One relationship with Course
    course = relationship("Course", back_populates="rounds")

class Course(Base):
    __tablename__ = "courses"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True, nullable=False)
    location = Column(String, nullable=False)
    par = Column(Integer, default=72)
    yardage = Column(Integer)
    archived = Column(Boolean, default=False)

    # One-to-Many relationship with Round
    rounds = relationship("Round", back_populates="course")
    
    # Many-to-Many relationship with Facility
    facilities = relationship("Facility", secondary=course_facility_association, back_populates="courses")

class Facility(Base):
    __tablename__ = "facilities"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True, nullable=False)
    facility_type = Column(String, nullable=False)  # e.g., "Pro Shop", "Restaurant", "Driving Range"

    # Many-to-Many relationship with Course
    courses = relationship("Course", secondary=course_facility_association, back_populates="facilities")