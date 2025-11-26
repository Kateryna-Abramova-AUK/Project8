from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, selectinload
from sqlalchemy import select, func
from typing import List
import models
import schemas
#from dependencies import get_db
from database import get_db

router = APIRouter(prefix="/products", tags=["products"])


@router.post("/", response_model=schemas.ProductOut, status_code=status.HTTP_201_CREATED)
def create_product(payload: schemas.ProductCreate, db: Session = Depends(get_db)):
    product = models.Product(**payload.model_dump(exclude={"tag_names"}))
    db.add(product)
    db.flush()

    for name in payload.tag_names:
        tag = db.scalar(select(models.Tag).where(models.Tag.name == name))
        if not tag:
            tag = models.Tag(name=name)
            db.add(tag)
            db.flush()
        product.tags.append(tag)

    db.commit()
    db.refresh(product)
    return product


@router.get("/", response_model=List[schemas.ProductOut])
def list_products(db: Session = Depends(get_db)):
    return db.scalars(
        select(models.Product)
        .where(models.Product.archived.is_(False))
        .options(selectinload(models.Product.tags))
    ).all()


@router.get("/{pid}", response_model=schemas.ProductOut)
def get_product(pid: int, db: Session = Depends(get_db)):
    product = db.scalars(
        select(models.Product)
        .where(models.Product.id == pid, models.Product.archived.is_(False))
        .options(selectinload(models.Product.tags))
    ).one_or_none()

    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return product


@router.put("/{pid}", response_model=schemas.ProductOut)
def update_product(pid: int, payload: schemas.ProductCreate, db: Session = Depends(get_db)):
    product = db.get(models.Product, pid)
    if not product or product.archived:
        raise HTTPException(status_code=404, detail="Product not found")

    for key, value in payload.model_dump(exclude={"tag_names"}).items():
        setattr(product, key, value)

    product.tags.clear()
    for name in payload.tag_names:
        tag = db.scalar(select(models.Tag).where(models.Tag.name == name))
        if not tag:
            tag = models.Tag(name=name)
            db.add(tag)
            db.flush()
        product.tags.append(tag)

    db.commit()
    db.refresh(product)
    return product


@router.delete("/{pid}", status_code=status.HTTP_204_NO_CONTENT)
def soft_delete_product(pid: int, db: Session = Depends(get_db)):
    product = db.get(models.Product, pid)
    if not product or product.archived:
        raise HTTPException(status_code=404, detail="Product not found")
    product.archived = True
    db.commit()


# Part 5
@router.get("/by-tag/{tag_name}", response_model=List[schemas.ProductOut])
def products_by_tag(tag_name: str, db: Session = Depends(get_db)):
    stmt = (
        select(models.Product)
        .join(models.product_tag)
        .join(models.Tag)
        .where(models.Tag.name == tag_name, models.Product.archived.is_(False))
        .options(selectinload(models.Product.tags))
    )
    return db.scalars(stmt).all()


# Part 5 & 6
@router.get("/with-many-tags", response_model=List[schemas.ProductOut])
def products_with_many_tags(min_tags: int = 2, db: Session = Depends(get_db)):
    stmt = (
        select(models.Product)
        .join(models.product_tag)
        .group_by(models.Product.id)
        .having(func.count(models.product_tag.c.tag_id) > min_tags)
        .options(selectinload(models.Product.tags))
    )
    return db.scalars(stmt).all()