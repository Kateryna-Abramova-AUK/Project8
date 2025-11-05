from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload, selectinload
from sqlalchemy import func, select
import models
import schemas
from dependencies import get_db
from typing import List

router = APIRouter(prefix="/golfers", tags=["golfers"])

@router.post("/", response_model=schemas.GolferOut, status_code=status.HTTP_201_CREATED)
def create_golfer(golfer_in: schemas.GolferCreate, db: Session = Depends(get_db)):
    """Create a new golfer with optional profile."""
    if db.query(models.Golfer).filter(models.Golfer.email == golfer_in.email).first():
        raise HTTPException(status_code=400, detail="Email already registered")
    if db.query(models.Golfer).filter(models.Golfer.username == golfer_in.username).first():
        raise HTTPException(status_code=400, detail="Username already taken")

    hashed_password = hash(golfer_in.password)  # In production, use proper password hashing
    db_golfer = models.Golfer(
        email=golfer_in.email,
        username=golfer_in.username,
        hashed_password=str(hashed_password)
    )
    db.add(db_golfer)
    db.flush()

    if golfer_in.profile:
        db_profile = models.GolferProfile(golfer_id=db_golfer.id, **golfer_in.profile.dict(exclude_unset=True))
        db.add(db_profile)

    db.commit()
    db.refresh(db_golfer)
    return db_golfer

@router.get("/", response_model=List[schemas.GolferOut])
def list_golfers(db: Session = Depends(get_db)):
    """List all golfers with their profiles and rounds."""
    return (
        db.query(models.Golfer)
        .options(joinedload(models.Golfer.profile), selectinload(models.Golfer.rounds))
        .filter(models.Golfer.archived == False)
        .all()
    )

@router.get("/{id}", response_model=schemas.GolferOut)
def get_golfer(id: int, db: Session = Depends(get_db)):
    """Get a golfer by ID with related data."""
    golfer = (
        db.query(models.Golfer)
        .options(
            joinedload(models.Golfer.profile),
            selectinload(models.Golfer.rounds).joinedload(models.Round.course)
        )
        .filter(models.Golfer.id == id, models.Golfer.archived == False)
        .first()
    )
    if not golfer:
        raise HTTPException(status_code=404, detail="Golfer not found")
    return golfer

@router.put("/{id}", response_model=schemas.GolferOut)
def update_golfer(id: int, golfer_in: schemas.GolferCreate, db: Session = Depends(get_db)):
    """Update a golfer."""
    golfer = db.query(models.Golfer).filter(models.Golfer.id == id, models.Golfer.archived == False).first()
    if not golfer:
        raise HTTPException(status_code=404, detail="Golfer not found")

    golfer.email = golfer_in.email
    golfer.username = golfer_in.username
    golfer.hashed_password = str(hash(golfer_in.password))

    if golfer_in.profile:
        if golfer.profile:
            for key, value in golfer_in.profile.dict(exclude_unset=True).items():
                setattr(golfer.profile, key, value)
        else:
            golfer.profile = models.GolferProfile(golfer_id=golfer.id, **golfer_in.profile.dict(exclude_unset=True))
            db.add(golfer.profile)

    db.commit()
    db.refresh(golfer)
    return golfer

@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_golfer(id: int, db: Session = Depends(get_db)):
    """Soft delete a golfer (archived=True)."""
    golfer = db.query(models.Golfer).filter(models.Golfer.id == id, models.Golfer.archived == False).first()
    if not golfer:
        raise HTTPException(status_code=404, detail="Golfer not found")
    golfer.archived = True
    db.commit()
    return

@router.get("/by-handicap/{max_handicap}", response_model=List[schemas.GolferOut])
def golfers_by_handicap(max_handicap: float, db: Session = Depends(get_db)):
    """Get golfers with handicap <= max_handicap using join and filter."""
    golfers = (
        select(models.Golfer)
        .join(models.GolferProfile)
        .filter(
            models.GolferProfile.handicap <= max_handicap,
            models.Golfer.archived == False
        )
    )
    result = db.execute(golfers).scalars().unique().all()
    return db.query(models.Golfer).filter(models.Golfer.id.in_([g.id for g in result])).options(
        joinedload(models.Golfer.profile),
        selectinload(models.Golfer.rounds)
    ).all()

@router.get("/with-many-rounds", response_model=List[schemas.GolferOut])
def golfers_with_many_rounds(min_rounds: int = 2, db: Session = Depends(get_db)):
    """Return golfers with more than N rounds using having(func.count(...))."""
    result = (
        db.query(models.Golfer)
        .join(models.Round)
        .filter(models.Round.archived == False, models.Golfer.archived == False)
        .group_by(models.Golfer.id)
        .having(func.count(models.Round.id) > min_rounds)
        .options(joinedload(models.Golfer.profile), selectinload(models.Golfer.rounds))
        .all()
    )
    return result

@router.get("/stats")
def golfer_stats(db: Session = Depends(get_db)):
    """Run select with func.count() with join and group_by, filtered with HAVING."""
    result = (
        db.query(
            models.Golfer.username,
            func.count(models.Round.id).label("round_count"),
            func.avg(models.Round.score).label("avg_score")
        )
        .join(models.Round)
        .filter(models.Round.archived == False, models.Golfer.archived == False)
        .group_by(models.Golfer.id, models.Golfer.username)
        .having(func.count(models.Round.id) > 1)
        .all()
    )
    return [
        {
            "username": r[0],
            "round_count": r[1],
            "avg_score": round(float(r[2]), 2) if r[2] else None
        }
        for r in result
    ]

@router.get("/avg-handicap")
def avg_handicap_per_golfer(db: Session = Depends(get_db)):
    """Calculate average handicap per golfer (aggregate example)."""
    result = (
        db.query(
            models.Golfer.username,
            func.avg(models.GolferProfile.handicap).label("avg_handicap")
        )
        .join(models.GolferProfile)
        .filter(models.Golfer.archived == False)
        .group_by(models.Golfer.id, models.Golfer.username)
        .all()
    )
    return [
        {
            "username": r[0],
            "avg_handicap": round(float(r[1]), 2) if r[1] else None
        }
        for r in result
    ]

