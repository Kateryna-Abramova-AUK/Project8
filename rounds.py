from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload, selectinload
from sqlalchemy import func, select
import models
import schemas
from dependencies import get_db
from typing import List

router = APIRouter(prefix="/rounds", tags=["rounds"])

@router.post("/", response_model=schemas.RoundOut, status_code=status.HTTP_201_CREATED)
def create_round(round_in: schemas.RoundCreate, db: Session = Depends(get_db)):
    # Verify golfer exists
    golfer = db.query(models.Golfer).filter(models.Golfer.id == round_in.golfer_id, models.Golfer.archived == False).first()
    if not golfer:
        raise HTTPException(status_code=404, detail="Golfer not found")
    
    # Verify course exists
    course = db.query(models.Course).filter(models.Course.id == round_in.course_id, models.Course.archived == False).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")

    db_round = models.Round(**round_in.dict(exclude_unset=True))
    db.add(db_round)
    db.commit()
    db.refresh(db_round)
    # Load related course data for response
    db_round = (
        db.query(models.Round)
        .options(joinedload(models.Round.course))
        .filter(models.Round.id == db_round.id)
        .first()
    )
    return db_round

@router.get("/", response_model=List[schemas.RoundOut])
def list_rounds(db: Session = Depends(get_db)):
    return (
        db.query(models.Round)
        .options(joinedload(models.Round.golfer), joinedload(models.Round.course))
        .filter(models.Round.archived == False)
        .all()
    )

@router.get("/{id}", response_model=schemas.RoundOut)
def get_round(id: int, db: Session = Depends(get_db)):
    round_obj = (
        db.query(models.Round)
        .options(joinedload(models.Round.golfer), joinedload(models.Round.course))
        .filter(models.Round.id == id, models.Round.archived == False)
        .first()
    )
    if not round_obj:
        raise HTTPException(status_code=404, detail="Round not found")
    return round_obj

@router.put("/{id}", response_model=schemas.RoundOut)
def update_round(id: int, round_in: schemas.RoundUpdate, db: Session = Depends(get_db)):
    round_obj = db.query(models.Round).filter(models.Round.id == id, models.Round.archived == False).first()
    if not round_obj:
        raise HTTPException(status_code=404, detail="Round not found")

    for key, value in round_in.dict(exclude_unset=True).items():
        setattr(round_obj, key, value)

    db.commit()
    db.refresh(round_obj)
    # Load related course data for response
    round_obj = (
        db.query(models.Round)
        .options(joinedload(models.Round.course))
        .filter(models.Round.id == round_obj.id)
        .first()
    )
    return round_obj

@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_round(id: int, db: Session = Depends(get_db)):
    round_obj = db.query(models.Round).filter(models.Round.id == id, models.Round.archived == False).first()
    if not round_obj:
        raise HTTPException(status_code=404, detail="Round not found")
    round_obj.archived = True
    db.commit()
    return

@router.get("/by-score/{max_score}", response_model=List[schemas.RoundOut])
def rounds_by_score(max_score: int, db: Session = Depends(get_db)):
    rounds_query = (
        select(models.Round)
        .join(models.Golfer)
        .join(models.Course)
        .filter(
            models.Round.score <= max_score,
            models.Round.archived == False
        )
    )
    result = db.execute(rounds_query).scalars().unique().all()
    return db.query(models.Round).filter(models.Round.id.in_([r.id for r in result])).options(
        joinedload(models.Round.golfer),
        joinedload(models.Round.course)
    ).all()

@router.get("/with-many-by-course", response_model=List[schemas.RoundOut])
def courses_with_many_rounds(min_rounds: int = 2, db: Session = Depends(get_db)):
    course_ids = (
        db.query(models.Course.id)
        .join(models.Round)
        .filter(models.Round.archived == False, models.Course.archived == False)
        .group_by(models.Course.id)
        .having(func.count(models.Round.id) > min_rounds)
        .all()
    )
    course_id_list = [cid[0] for cid in course_ids]
    return (
        db.query(models.Round)
        .filter(models.Round.course_id.in_(course_id_list), models.Round.archived == False)
        .options(joinedload(models.Round.golfer), joinedload(models.Round.course))
        .all()
    )

@router.get("/stats")
def round_stats(db: Session = Depends(get_db)):
    result = (
        db.query(
            models.Course.name,
            func.count(models.Round.id).label("round_count"),
            func.avg(models.Round.score).label("avg_score")
        )
        .join(models.Round)
        .filter(models.Round.archived == False, models.Course.archived == False)
        .group_by(models.Course.id, models.Course.name)
        .having(func.count(models.Round.id) > 1)
        .all()
    )
    return [
        {
            "course_name": r[0],
            "round_count": r[1],
            "avg_score": round(float(r[2]), 2) if r[2] else None
        }
        for r in result
    ]

@router.get("/avg-score-per-course")
def avg_score_per_course(db: Session = Depends(get_db)):
    result = (
        db.query(
            models.Course.name,
            func.avg(models.Round.score).label("avg_score")
        )
        .join(models.Round)
        .filter(models.Round.archived == False, models.Course.archived == False)
        .group_by(models.Course.id, models.Course.name)
        .all()
    )
    return [
        {
            "course_name": r[0],
            "avg_score": round(float(r[1]), 2) if r[1] else None
        }
        for r in result
    ]

