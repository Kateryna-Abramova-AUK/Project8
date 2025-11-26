from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, selectinload
from sqlalchemy import select, func
from typing import List
import models
import schemas
#from dependencies import get_db
from database import get_db

router = APIRouter(prefix="/users", tags=["users"])


def _hash(p: str) -> str:
    return f"hashed_{p}"  


@router.post("/", response_model=schemas.UserOut, status_code=status.HTTP_201_CREATED)
def create_user(payload: schemas.UserCreate, db: Session = Depends(get_db)):
    if db.scalar(select(models.User).where(models.User.email == payload.email)):
        raise HTTPException(400, "Email already registered")
    if db.scalar(select(models.User).where(models.User.username == payload.username)):
        raise HTTPException(400, "Username taken")

    user = models.User(
        email=payload.email,
        username=payload.username,
        hashed_password=_hash(payload.password),
    )
    db.add(user)
    db.flush()

    if payload.profile:
        db.add(models.UserProfile(user_id=user.id, **payload.profile.model_dump()))

    db.commit()
    db.refresh(user)
    return user


@router.get("/", response_model=List[schemas.UserOut])
def list_users(db: Session = Depends(get_db)):
    return db.scalars(
        select(models.User)
        .where(models.User.archived.is_(False))
        .options(selectinload(models.User.profile), selectinload(models.User.orders))
    ).all()


@router.get("/{uid}", response_model=schemas.UserOut)
def get_user(uid: int, db: Session = Depends(get_db)):
    user = db.scalars(
        select(models.User)
        .where(models.User.id == uid, models.User.archived.is_(False))
        .options(selectinload(models.User.profile), selectinload(models.User.orders))
    ).one_or_none()

    if not user:
        raise HTTPException(404, "User not found")
    return user


@router.put("/{uid}", response_model=schemas.UserOut)
def update_user(uid: int, payload: schemas.UserCreate, db: Session = Depends(get_db)):
    user = db.get(models.User, uid)
    if not user or user.archived:
        raise HTTPException(404, "User not found")

    user.email = payload.email
    user.username = payload.username
    user.hashed_password = _hash(payload.password)

    if payload.profile:
        if user.profile:
            for k, v in payload.profile.model_dump(exclude_unset=True).items():
                setattr(user.profile, k, v)
        else:
            user.profile = models.UserProfile(user_id=user.id, **payload.profile.model_dump())
            db.add(user.profile)

    db.commit()
    db.refresh(user)
    return user


@router.delete("/{uid}", status_code=status.HTTP_204_NO_CONTENT)
def soft_delete_user(uid: int, db: Session = Depends(get_db)):
    user = db.get(models.User, uid)
    if not user or user.archived:
        raise HTTPException(404, "User not found")
    user.archived = True
    db.commit()


# Part 6
@router.get("/stats")
def user_order_stats(db: Session = Depends(get_db)):
    stmt = (
        select(
            models.User.username,
            func.count(models.Order.id).label("orders"),
            func.sum(models.Order.total_amount).label("spent")
        )
        .join(models.Order)
        .where(models.User.archived.is_(False), models.Order.archived.is_(False))
        .group_by(models.User.id, models.User.username)
        .having(func.count(models.Order.id) > 1)
    )
    rows = db.execute(stmt).all()
    return [{"username": r.username, "orders": r.orders, "spent": float(r.spent or 0)} for r in rows]


@router.get("/avg-order")
def avg_order_per_user(db: Session = Depends(get_db)):
    stmt = (
        select(
            models.User.username,
            func.avg(models.Order.total_amount).label("avg_spent")
        )
        .join(models.Order)
        .where(models.User.archived.is_(False), models.Order.archived.is_(False))
        .group_by(models.User.id, models.User.username)
    )
    rows = db.execute(stmt).all()
    return [{"username": r[0], "avg_spent": round(r[1], 2) if r[1] else 0} for r in rows]