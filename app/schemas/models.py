# Pydantic models for requests and responses

from pydantic import BaseModel
from typing import Optional

class Transaction(BaseModel):
    type: str
    amount: float
    description: Optional[str]
    raw_text: Optional[str]
    transaction_date: Optional[str]

class User(BaseModel):
    id: int
    whatsapp_number: str
    created_at: Optional[str]
