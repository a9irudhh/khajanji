# File: app/agents/transaction_agent.py

import logging
import json
import re
from datetime import datetime, timezone
from typing import Optional, Literal
from pydantic import BaseModel, Field, ValidationError

from app.llm.llm_client import GeminiClient

logger = logging.getLogger(__name__)

# REASON: Pydantic models provide a clear, self-documenting data structure.
# They automatically parse and validate the JSON from the LLM, raising
# errors if the data is malformed, which is much cleaner than manual checks.
class TransactionData(BaseModel):
    type: Literal["income", "expense"]
    amount: float = Field(gt=0, description="The transaction amount, must be positive.")
    description: str
    transaction_date: str = Field(pattern=r'\d{4}-\d{2}-\d{2}')

class TransactionAgent:
    def __init__(self, llm_api_key: str):
        self.llm = GeminiClient(api_key=llm_api_key)

    def _parse_and_validate_response(self, llm_response: str) -> Optional[TransactionData]:
        """
        Parses the raw LLM response string, validates it, and returns a TransactionData object.
        # REASON: Isolates the parsing logic from the LLM interaction logic, improving code clarity.
        """
        # Defensive regex to find the JSON blob, as LLMs can add extra text.
        json_match = re.search(r'\{.*\}', llm_response, re.DOTALL)
        if not json_match:
            logger.warning(f"No JSON object found in LLM response: {llm_response}")
            return None

        json_str = json_match.group()
        try:
            # Pydantic handles both parsing and validation in one step.
            return TransactionData.model_validate_json(json_str)
        except (ValidationError, json.JSONDecodeError) as e:
            logger.error(f"Failed to validate/parse LLM JSON response: {json_str}. Error: {e}")
            return None

    async def extract_transaction(self, message: str) -> Optional[TransactionData]:
        """
        Uses Gemini to extract transaction details and returns a validated TransactionData object.
        Returns None if extraction or validation fails.
        """
        # REASON: Include the current date in the prompt so the LLM can add it to the transaction data.
        current_date = datetime.now(timezone.utc).strftime('%Y-%m-%d')
        
        prompt = f"""EXTRACT TRANSACTION DATA FROM USER MESSAGE

TASK:
Analyze the user's message and the current date. Extract the transaction details and respond with ONLY a valid JSON object.

CURRENT DATE: {current_date}

AMOUNT CONVERSIONS:
- "1k" = 1000
- "2.5k" = 2500

TYPE RULES:
- "income": earned, received, got, salary, profit, bonus, gift
- "expense": spent, paid, bought, cost, fee, bill, charge

JSON_OUTPUT_SCHEMA:
{{
  "type": "income|expense",
  "amount": <number>,
  "description": "<string>",
  "transaction_date": "{current_date}"
}}

EXAMPLES:
- User Message: "spent 500 on groceries" -> {{"type": "expense", "amount": 500, "description": "groceries", "transaction_date": "{current_date}"}}
- User Message: "earned 2k from freelance" -> {{"type": "income", "amount": 2000, "description": "freelance", "transaction_date": "{current_date}"}}

USER MESSAGE: "{message}"

JSON RESPONSE:"""

        # REASON: This is the critical change. We call the async 'query' method directly
        # instead of wrapping a sync call in 'asyncio.to_thread'. This is far more efficient.
        response = await self.llm.query(prompt, max_tokens=150)
        
        return self._parse_and_validate_response(response)

    async def correct_last_transaction(self, user_id: int) -> bool:
        """
        Placeholder for logic to delete the most recent transaction for a given user.
        In a real app, this would interact with your database service.
        """
        logger.info(f"Placeholder: Deleting last transaction for user_id {user_id}")
        # Example DB call: await db_client.transaction.delete_many(where={'userId': user_id}, order={'createdAt': 'desc'}, take=1)
        return True