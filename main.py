from fastapi import FastAPI
from database import Base, engine
import golfer
import product
import rounds
import user

app = FastAPI(
    title="Gol SQLAlchemy 2.0 Demo",
    description="assignment project 8",
    version="1.0"
)

Base.metadata.create_all(bind=engine)

app.include_router(user.router)
app.include_router(product.router)
app.include_router(golfer.router)
app.include_router(rounds.router)

@app.get("/")
def home():
    return {"message": "API is running! Go to /docs → http://127.0.0.1:8000/docs"}