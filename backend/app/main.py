import os
from typing import Optional, List
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from motor.motor_asyncio import AsyncIOMotorClient
from bson import ObjectId

MONGO_URL = os.getenv("MONGO_URL", "mongodb://localhost:27017")
MONGO_DB = os.getenv("MONGO_DB", "appdb")

class PyObjectId(ObjectId):
    @classmethod
    def __get_validators__(cls):
        yield cls.validate
    @classmethod
    def validate(cls, v):
        if isinstance(v, ObjectId):
            return v
        if not ObjectId.is_valid(v):
            raise ValueError("Invalid ObjectId")
        return ObjectId(v)

class ItemCreate(BaseModel):
    title: str = Field(..., max_length=100)
    description: Optional[str] = None

class ItemUpdate(BaseModel):
    title: Optional[str] = Field(None, max_length=100)
    description: Optional[str] = None
    done: Optional[bool] = None

class ItemOut(BaseModel):
    id: str
    title: str
    description: Optional[str] = None
    done: bool

def serialize(doc) -> ItemOut:
    return ItemOut(
        id=str(doc["_id"]),
        title=doc["title"],
        description=doc.get("description"),
        done=doc.get("done", False),
    )

app = FastAPI(title="FastAPI CRUD (Mongo)")

origins = [o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",")]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

mongo_client: AsyncIOMotorClient | None = None

@app.on_event("startup")
async def on_startup():
    global mongo_client, db, items
    mongo_client = AsyncIOMotorClient(MONGO_URL)
    db = mongo_client[MONGO_DB]
    items = db["items"]
    await items.create_index("title")

@app.on_event("shutdown")
async def on_shutdown():
    mongo_client.close()

@app.get("/health")
async def health():
    return {"status": "ok"}

@app.get("/items", response_model=List[ItemOut])
async def list_items():
    docs = []
    async for d in items.find().sort("_id", -1):
        docs.append(serialize(d))
    return docs

@app.get("/items/{item_id}", response_model=ItemOut)
async def get_item(item_id: str):
    doc = await items.find_one({"_id": PyObjectId.validate(item_id)})
    if not doc:
        raise HTTPException(404, "Item not found")
    return serialize(doc)

@app.post("/items", response_model=ItemOut, status_code=201)
async def create_item(payload: ItemCreate):
    doc = {"title": payload.title, "description": payload.description, "done": False}
    res = await items.insert_one(doc)
    doc["_id"] = res.inserted_id
    return serialize(doc)

@app.put("/items/{item_id}", response_model=ItemOut)
async def update_item(item_id: str, payload: ItemUpdate):
    oid = PyObjectId.validate(item_id)
    update = {k: v for k, v in payload.model_dump(exclude_unset=True).items()}
    if not update:
        doc = await items.find_one({"_id": oid})
        if not doc:
            raise HTTPException(404, "Item not found")
        return serialize(doc)
    res = await items.find_one_and_update({"_id": oid}, {"$set": update}, return_document=True)
    if not res:
        raise HTTPException(404, "Item not found")
    return serialize(res)

@app.delete("/items/{item_id}", status_code=204)
async def delete_item(item_id: str):
    res = await items.delete_one({"_id": PyObjectId.validate(item_id)})
    if res.deleted_count == 0:
        raise HTTPException(404, "Item not found")