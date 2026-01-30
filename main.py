from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="{{PROJECT_NAME}}")


class Item(BaseModel):
    name: str
    description: str = None


@app.get("/")
def read_root():
    return {"message": "Hello from {{PROJECT_NAME}}"}


@app.get("/items/{item_id}")
def read_item(item_id: int, q: str = None):
    return {"item_id": item_id, "q": q}


@app.post("/items/")
def create_item(item: Item):
    return item
