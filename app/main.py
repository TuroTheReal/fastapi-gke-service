from typing import Annotated

from fastapi import FastAPI, Query
from pydantic import BaseModel

app = FastAPI()

Name = Annotated[str, Query(min_length=1, max_length=100, pattern=r"\S")]


class Greeting(BaseModel):
    message: str


@app.get("/hello")
async def greeting(firstname: Name, lastname: Name) -> Greeting:
    return Greeting(message=f"hello world {firstname} {lastname}")


@app.get("/health")
async def health_check() -> dict[str, str]:
    return {"status": "healthy"}
