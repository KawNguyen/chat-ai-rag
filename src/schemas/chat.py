from typing import List
from pydantic import BaseModel

class QueryRequest(BaseModel):
    query: str

class LaptopUpgrade(BaseModel):
    ram: str
    ssd: str

class LaptopRecommendation(BaseModel):
    rank: int
    name: str
    brand: str
    generation: str
    cpu: str
    gpu: str
    gpu_type: str
    ram: str
    ssd: str
    screen: str
    price: str
    link: str
    usage: str
    content_search: str
    upgrade: LaptopUpgrade

class QueryResponse(BaseModel):
    assistant_message: str
