from fastapi import FastAPI
from database import engine, Base
import golfer
import rounds

app = FastAPI(title="Golf API")

Base.metadata.create_all(bind=engine)

app.include_router(golfer.router)
app.include_router(rounds.router)

@app.get("/")
def root():
    return {"message": "Golf API Running"}