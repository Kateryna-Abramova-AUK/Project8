from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload, selectinload
from sqlalchemy import select, func
from typing import List

import models
import schemas
import dependencies


router = APIRouter(prefix="/golfers", tags=["golfers"])

def _hash_password(p: str) -> str:
    return f"hashed_{p}" 

@router.post("/", response_model=schemas.GolferOut, status_code=status.HTTP_201_CREATED)
def create_golfer(golfer_in: schemas.GolferCreate, db: Session = Depends(dependencies.get_db)):
    if db.scalar(select(models.Golfer).where(models.Golfer.email == golfer_in.email)):
        raise HTTPException(400, "Email already registered")
    if db.scalar(select(models.Golfer).where(models.Golfer.username == golfer_in.username)):
        raise HTTPException(400, "Username already taken")

    golfer = models.Golfer(
        email=golfer_in.email,
        username=golfer_in.username,
        hashed_password=_hash_password(golfer_in.password)
    )
    db.add(golfer)
    db.flush()

    if golfer_in.profile:
        db.add(models.GolferProfile(golfer_id=golfer.id, **golfer_in.profile.model_dump()))

    db.commit()
    db.refresh(golfer)
    return golfer


@router.get("/", response_model=List[schemas.GolferOut])
def list_golfers(db: Session = Depends(dependencies.get_db)):
    return db.scalars(
        select(models.Golfer)
        .where(models.Golfer.archived.is_(False))
        .options(joinedload(models.Golfer.profile), selectinload(models.Golfer.rounds))
    ).all()


@router.get("/{id}", response_model=schemas.GolferOut)
def get_golfer(id: int, db: Session = Depends(dependencies.get_db)):
    golfer = db.scalars(
        select(models.Golfer)
        .where(models.Golfer.id == id, models.Golfer.archived.is_(False))
        .options(
            joinedload(models.Golfer.profile),
            selectinload(models.Golfer.rounds).joinedload(models.Round.course)
        )
    ).one_or_none()

    if not golfer:
        raise HTTPException(404, "Golfer not found")
    return golfer


@router.put("/{id}", response_model=schemas.GolferOut)
def update_golfer(id: int, golfer_in: schemas.GolferCreate, db: Session = Depends(dependencies.get_db)):
    golfer = db.get(models.Golfer, id)
    if not golfer or golfer.archived:
        raise HTTPException(404, "Golfer not found")

    golfer.email = golfer_in.email
    golfer.username = golfer_in.username
    golfer.hashed_password = _hash_password(golfer_in.password)

    if golfer_in.profile:
        if golfer.profile:
            for k, v in golfer_in.profile.model_dump(exclude_unset=True).items():
                setattr(golfer.profile, k, v)
        else:
            golfer.profile = models.GolferProfile(golfer_id=golfer.id, **golfer_in.profile.model_dump())
            db.add(golfer.profile)

    db.commit()
    db.refresh(golfer)
    return golfer


@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_golfer(id: int, db: Session = Depends(dependencies.get_db)):
    golfer = db.get(models.Golfer, id)
    if not golfer or golfer.archived:
        raise HTTPException(404, "Golfer not found")
    golfer.archived = True
    db.commit()


@router.get("/by-handicap/{max_handicap}", response_model=List[schemas.GolferOut])
def golfers_by_handicap(max_handicap: float, db: Session = Depends(dependencies.get_db)):
    stmt = (
        select(models.Golfer)
        .join(models.GolferProfile)
        .where(models.GolferProfile.handicap <= max_handicap, models.Golfer.archived.is_(False))
        .options(joinedload(models.Golfer.profile), selectinload(models.Golfer.rounds))
    )
    return db.scalars(stmt).all()


@router.get("/with-many-rounds", response_model=List[schemas.GolferOut])
def golfers_with_many_rounds(min_rounds: int = 2, db: Session = Depends(dependencies.get_db)):
    stmt = (
        select(models.Golfer)
        .join(models.Round)
        .where(models.Round.archived.is_(False), models.Golfer.archived.is_(False))
        .group_by(models.Golfer.id)
        .having(func.count(models.Round.id) > min_rounds)
        .options(joinedload(models.Golfer.profile), selectinload(models.Golfer.rounds))
    )
    return db.scalars(stmt).all()


@router.get("/stats")
def golfer_stats(db: Session = Depends(dependencies.get_db)):
    result = db.execute(
        select(
            models.Golfer.username,
            func.count(models.Round.id),
            func.avg(models.Round.score)
        )
        .join(models.Round)
        .where(models.Round.archived.is_(False))
        .group_by(models.Golfer.id, models.Golfer.username)
        .having(func.count(models.Round.id) > 1)
    ).all()

    return [
        {"username": r[0], "rounds": r[1], "avg_score": round(r[2], 2) if r[2] else None}
        for r in result
    ]