# app/routers/user.py
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, selectinload
from sqlalchemy import select, func
from typing import List
from .. import models, schemas, dependencies

router = APIRouter(prefix="/users", tags=["users"])


def _hash(p: str) -> str:
    # replace with bcrypt in real code
    return f"hashed_{p}"


# ---------- CRUD ----------
@router.post("/", response_model=schemas.UserOut, status_code=status.HTTP_201_CREATED)
def create_user(payload: schemas.UserCreate, db: Session = Depends(dependencies.get_db)):
    if db.scalar(select(models.User).where(models.User.email == payload.email)):
        raise HTTPException(400, "Email already registered")
    if db.scalar(select(models.User).where(models.User.username == payload.username)):
        raise HTTPException(400, "Username taken")

    db_user = models.User(
        email=payload.email,
        username=payload.username,
        hashed_password=_hash(payload.password),
    )
    db.add(db_user)
    db.flush()   # get id

    if payload.profile:
        db.add(models.UserProfile(user_id=db_user.id, **payload.profile.model_dump()))
    db.commit()
    db.refresh(db_user)
    return db_user


@router.get("/", response_model=List[schemas.UserOut])
def list_users(db: Session = Depends(dependencies.get_db)):
    stmt = (
        select(models.User)
        .where(models.User.archived == False)
        .options(selectinload(models.User.profile), selectinload(models.User.orders))
    )
    return db.scalars(stmt).all()


@router.get("/{uid}", response_model=schemas.UserOut)
def get_user(uid: int, db: Session = Depends(dependencies.get_db)):
    stmt = (
        select(models.User)
        .where(models.User.id == uid, models.User.archived == False)
        .options(selectinload(models.User.profile), selectinload(models.User.orders))
    )
    user = db.scalars(stmt).one_or_none()
    if not user:
        raise HTTPException(404, "User not found")
    return user


@router.put("/{uid}", response_model=schemas.UserOut)
def update_user(uid: int, payload: schemas.UserCreate, db: Session = Depends(dependencies.get_db)):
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
            db.add(models.UserProfile(user_id=user.id, **payload.profile.model_dump()))
    db.commit()
    db.refresh(user)
    return user


@router.delete("/{uid}", status_code=status.HTTP_204_NO_CONTENT)
def soft_delete_user(uid: int, db: Session = Depends(dependencies.get_db)):
    user = db.get(models.User, uid)
    if not user or user.archived:
        raise HTTPException(404, "User not found")
    user.archived = True
    db.commit()


# ---------- Advanced ----------
@router.get("/stats")
def user_order_stats(db: Session = Depends(dependencies.get_db)):
    stmt = (
        select(
            models.User.username,
            func.count(models.Order.id).label("orders"),
            func.sum(models.Order.total_amount).label("spent")
        )
        .join(models.Order)
        .where(models.User.archived == False, models.Order.archived == False)
        .group_by(models.User.id, models.User.username)
        .having(func.count(models.Order.id) > 1)
    )
    rows = db.execute(stmt).all()
    return [{"username": r[0], "orders": r[1], "spent": r[2]} for r in rows]


@router.get("/avg-order")
def avg_order_per_user(db: Session = Depends(dependencies.get_db)):
    stmt = (
        select(
            models.User.username,
            func.avg(models.Order.total_amount).label("avg")
        )
        .join(models.Order)
        .where(models.User.archived == False, models.Order.archived == False)
        .group_by(models.User.id, models.User.username)
    )
    rows = db.execute(stmt).all()
    return [{"username": r[0], "avg": round(r[1], 2)} for r in rows]