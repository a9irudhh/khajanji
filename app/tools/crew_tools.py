# File: app/tools/crew_tools.py

# CORRECT IMPORT: Import 'tool' (singular), which is the decorator function.
from crewai.tools import tool
from . import db_tools
import asyncio
import json
import logging

logger = logging.getLogger(__name__)

def _run_async_tool(async_func, *args, **kwargs):
    """
    Runs an async function in a new event loop. This is a bridge to allow
    the synchronous CrewAI tool environment to call our async DB functions.
    """
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    
    try:
        return loop.run_until_complete(async_func(*args, **kwargs))
    except Exception as e:
        logger.error(f"Error running async tool {async_func.__name__}: {e}")
        return f"An error occurred: {str(e)}"

# CORRECT DECORATOR: Use '@tool' (singular)
@tool("Save Transaction Tool")
def save_transaction_tool(user_whatsapp: str, transaction_json: str) -> str:
    """
    Saves a transaction to the database for a given user.
    The input must be a valid JSON string with 'type', 'amount', and 'description'.
    """
    try:
        data = json.loads(transaction_json)
        saved_record = _run_async_tool(db_tools.save_transaction, user_whatsapp, data)
        return f"Successfully saved transaction: {json.dumps(saved_record)}"
    except Exception as e:
        return f"Error: Failed to save transaction. Invalid JSON or database error. Details: {e}"

# CORRECT DECORATOR: Use '@tool' (singular)
@tool("Query Transactions Tool")
def query_transactions_tool(user_whatsapp: str, date_range: str = "this month") -> str:
    """
    Queries and returns recent transactions for a user from the database.
    Can filter by date_range: 'today', 'this week', 'this month', 'last month'.
    """
    transactions = _run_async_tool(db_tools.query_transactions, user_whatsapp, date_range)
    if isinstance(transactions, str) and "error" in transactions.lower():
         return transactions
    if not transactions:
        return "No transactions found."
    return json.dumps(transactions)

# CORRECT DECORATOR: Use '@tool' (singular)
@tool("Delete Last Transaction Tool")
def delete_last_transaction_tool(user_whatsapp: str) -> str:
    """Deletes the most recent transaction for a user from the database."""
    success = _run_async_tool(db_tools.delete_last_transaction, user_whatsapp)
    if isinstance(success, str) and "error" in success.lower():
        return success
    return "Successfully deleted the last transaction." if success else "No recent transaction found to delete."