# File: app/tools/db_tools.py

import logging
from prisma import Prisma
from datetime import datetime, timezone, timedelta
from typing import List, Dict, Optional
from decimal import Decimal
import pytz # `pip install pytz` is needed for timezone handling

# Initialize the Prisma client once.
prisma = Prisma()
logger = logging.getLogger(__name__)

# BEST PRACTICE: Define the server's local timezone to align with user expectations
IST = pytz.timezone('Asia/Kolkata')

# --- Private Helper Functions ---

async def _get_user_by_whatsapp(whatsapp_number: str):
    """DRY helper to find a user by their WhatsApp number."""
    return await prisma.user.find_unique(where={"whatsapp_number": whatsapp_number})

# --- Public API Functions ---

async def ensure_user_exists(user_whatsapp: str) -> dict:
    """Ensure a user exists in the database, creating them if necessary."""
    user = await _get_user_by_whatsapp(user_whatsapp)
    if not user:
        logger.info(f"User with WhatsApp number {user_whatsapp} not found. Creating new user.")
        user = await prisma.user.create(data={"whatsapp_number": user_whatsapp})
    
    return user.model_dump()

async def save_transaction(user_whatsapp: str, transaction_data: dict) -> dict:
    """Save a transaction to the database after ensuring the user exists."""
    user = await _get_user_by_whatsapp(user_whatsapp)
    if not user:
        user_info = await ensure_user_exists(user_whatsapp)
        user_id = user_info['id']
    else:
        user_id = user.id

    # BEST PRACTICE: Use Decimal for financial calculations to avoid float precision errors.
    amount = Decimal(transaction_data.get("amount", 0))

    transaction = await prisma.transaction.create(
        data={
            "user_id": user_id,
            "transaction_type": transaction_data.get("type"),
            "amount": amount,
            "description": transaction_data.get("description", ""),
            "raw_text": transaction_data.get("raw_text", ""),
            "transaction_date": datetime.now(timezone.utc)
        }
    )
    
    # FIX: Use model_dump() which correctly handles serializing Decimal and datetime objects.
    return transaction.model_dump()

async def delete_last_transaction(user_whatsapp: str) -> bool:
    """Delete the most recent transaction for a user."""
    user = await _get_user_by_whatsapp(user_whatsapp)
    if not user:
        logger.warning(f"Attempted to delete last transaction for non-existent user: {user_whatsapp}")
        return False
    
    last_transaction = await prisma.transaction.find_first(
        where={"user_id": user.id},
        order={"transaction_date": "desc"}
    )
    
    if not last_transaction:
        logger.info(f"No transactions found to delete for user: {user_whatsapp}")
        return False
    
    await prisma.transaction.delete(where={"id": last_transaction.id})
    logger.info(f"Deleted transaction {last_transaction.id} for user {user_whatsapp}")
    return True

async def query_transactions(user_whatsapp: str, date_range: Optional[str] = "this month", limit: int = 50) -> List[Dict]:
    """Query transactions for a user with optional date filtering."""
    user = await _get_user_by_whatsapp(user_whatsapp)
    if not user:
        return []
    
    # BUGFIX: Use the local timezone (IST) for calculations to match user expectations.
    now_ist = datetime.now(IST)
    where_clause = {"user_id": user.id}
    
    date_filter = {}
    if date_range:
        range_str = date_range.lower()
        if range_str == "today":
            start_date = now_ist.replace(hour=0, minute=0, second=0, microsecond=0)
            date_filter = {"gte": start_date}
        elif range_str == "this week":
            start_date = now_ist - timedelta(days=now_ist.weekday())
            date_filter = {"gte": start_date.replace(hour=0, minute=0, second=0, microsecond=0)}
        elif range_str == "this month":
            start_date = now_ist.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            date_filter = {"gte": start_date}
        elif range_str == "last month":
            # Correctly calculate the start of the current month in IST
            start_of_this_month = now_ist.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            # The end of last month is the start of this month
            end_of_last_month = start_of_this_month
            # The start of last month
            start_of_last_month = (end_of_last_month - timedelta(days=1)).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            date_filter = {"gte": start_of_last_month, "lt": end_of_last_month}

    if date_filter:
        where_clause["transaction_date"] = date_filter
    
    transactions = await prisma.transaction.find_many(
        where=where_clause,
        order={"transaction_date": "desc"},
        take=limit
    )
    
    # FIX: Use model_dump() instead of the deprecated dict() to serialize Prisma models.
    return [t.model_dump() for t in transactions]