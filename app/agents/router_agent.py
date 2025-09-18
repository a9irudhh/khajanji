# File: app/agents/router_agent.py

import logging
from enum import Enum
from app.llm.llm_client import GeminiClient # Assuming this is your async client

logger = logging.getLogger(__name__)

# REASON: Using an Enum makes your intents structured, type-safe, and self-documenting.
# It prevents typos and ensures you always work with a known set of valid intents.
# Inheriting from 'str' allows you to treat enum members as strings directly.
class BotIntent(str, Enum):
    START = "start"
    LOG_TRANSACTION = "log_transaction"
    QUERY_HISTORY = "query_history"
    ANALYZE_HISTORY = "analyze_history"
    CORRECT_ENTRY = "correct_entry"
    UNKNOWN = "unknown" # A fallback for when classification fails

class RouterAgent:
    """
    Classifies user messages into predefined intents using an LLM.
    """
    
    # REASON: Storing the prompt as a template constant is more efficient than rebuilding
    # it on every call. It also makes the code cleaner.
    _PROMPT_TEMPLATE = """CLASSIFY USER INTENT FOR FINANCE BOT

You must respond with only ONE of the following category names.

CATEGORIES:
- start: User is starting bot or wants welcome (start, hello, hi, help, welcome, menu, commands, onboard)
- log_transaction: User wants to record a money transaction (spent, earned, received, paid, bought, income, expense, salary)
- query_history: User wants to see their transaction list (show, list, view, display, transactions, history, records, entries)
- analyze_history: User wants a spending analysis or summary (analyze, insights, summary, patterns, breakdown, report, trends)
- correct_entry: User wants to delete or fix a transaction (delete, remove, undo, cancel, correct, fix, mistake, wrong)

EXAMPLES:
"/start" -> start
"hello there" -> start
"show me my recent expenses" -> query_history
"I received 1500 rupees for my freelance gig" -> log_transaction
"analyze my spending for august" -> analyze_history
"oops delete the last one" -> correct_entry
"paid 450 for dinner" -> log_transaction

USER MESSAGE: "{message}"

CATEGORY:"""

    def __init__(self, llm_api_key: str):
        self.llm = GeminiClient(api_key=llm_api_key)
        # REASON: Create a set of valid intent values for quick, efficient lookup.
        self._valid_intents = {member.value for member in BotIntent}

    async def classify_intent(self, message: str) -> BotIntent:
        """
        Uses Google Gemini to asynchronously classify the user's intent.
        Returns a BotIntent enum member.
        """
        prompt = self._PROMPT_TEMPLATE.format(message=message)

        # REASON: Consistent async API. Assumes a simple 'query' method on the client.
        # A short 'max_tokens' is good for classification to prevent long answers.
        raw_intent = await self.llm.query(prompt, max_tokens=10)
        
        # REASON: Adds robustness. The LLM might return extra spaces or different casing.
        clean_intent = raw_intent.strip().lower()

        # REASON: Validates the LLM's output against our known intents.
        # This prevents the application from crashing or behaving unexpectedly
        # if the LLM returns something weird.
        if clean_intent in self._valid_intents:
            return BotIntent(clean_intent)
        else:
            logger.warning(
                f"LLM returned an unknown intent: '{raw_intent}'. Defaulting to UNKNOWN."
            )
            return BotIntent.UNKNOWN