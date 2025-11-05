# app/routers/product.py
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import select
from typing import List
from .. import models, schemas, dependencies

router = APIRouter(prefix="/products", tags=["products"])

@router.post("/", response_model=schemas.ProductOut, status_code=status.HTTP_201_CREATED)
def create_product(payload: schemas.ProductCreate, db: Session = Depends(dependencies.get_db)):
    db_product = models.Product(
        name=payload.name,
        description=payload.description,
        price=payload.price,
        stock=payload.stock
    )
    
    # Handle tags
    for tag_name in payload.tag_names:
        tag = db.scalar(select(models.Tag).where(models.Tag.name == tag_name))
        if not tag:
            tag = models.Tag(name=tag_name)
            db.add(tag)
            db.flush()
        db_product.tags.append(tag)
    
    db.add(db_product)
    db.commit()
    db.refresh(db_product)
    return db_product

@router.get("/", response_model=List[schemas.ProductOut])
def list_products(db: Session = Depends(dependencies.get_db)):
    stmt = select(models.Product).where(models.Product.archived == False)
    return db.scalars(stmt).all()

@router.get("/{pid}", response_model=schemas.ProductOut)
def get_product(pid: int, db: Session = Depends(dependencies.get_db)):
    product = db.get(models.Product, pid)
    if not product or product.archived:
        raise HTTPException(404, "Product not found")
    return product

@router.put("/{pid}", response_model=schemas.ProductOut)
def update_product(pid: int, payload: schemas.ProductCreate, db: Session = Depends(dependencies.get_db)):
    product = db.get(models.Product, pid)
    if not product or product.archived:
        raise HTTPException(404, "Product not found")
    
    # Update basic fields
    product.name = payload.name
    product.description = payload.description
    product.price = payload.price
    product.stock = payload.stock
    
    # Update tags
    product.tags = []
    for tag_name in payload.tag_names:
        tag = db.scalar(select(models.Tag).where(models.Tag.name == tag_name))
        if not tag:
            tag = models.Tag(name=tag_name)
            db.add(tag)
            db.flush()
        product.tags.append(tag)
    
    db.commit()
    db.refresh(product)
    return product

@router.delete("/{pid}", status_code=status.HTTP_204_NO_CONTENT)
def soft_delete_product(pid: int, db: Session = Depends(dependencies.get_db)):
    product = db.get(models.Product, pid)
    if not product or product.archived:
        raise HTTPException(404, "Product not found")
    product.archived = True
    db.commit()