# Assuming your GeminiClient is updated to be async
from app.llm.llm_client import GeminiClient 
from typing import List, Dict, Any

class AnalystAgent:
    """
    An intelligent agent that uses an LLM to analyze financial transactions.
    """
    def __init__(self, llm_api_key: str):
        self.llm = GeminiClient(api_key=llm_api_key)

    def _format_transactions_for_prompt(self, transactions: List[Dict[str, Any]]) -> str:
        """
        Private helper method to convert a list of transaction dicts into a clean string.
        # REASON: Avoids repeating this formatting logic in multiple methods.
        """
        return "\n".join([
            f"- {t.get('transaction_type', 'unknown').capitalize()}: Rs{t.get('amount', 0):,.2f} for '{t.get('description', 'N/A')}'"
            for t in transactions
        ])

    async def _generate_analysis(self, prompt: str) -> str:
        """
        Private helper method to query the LLM asynchronously.
        # REASON: Centralizes the LLM call, making it easy to manage or change.
        """
        # Assuming GeminiClient.query is now an async method
        analysis = await self.llm.query(prompt, max_tokens=150)
        return analysis

    async def get_specific_analysis(self, transactions: List[Dict[str, Any]], user_query: str) -> str:
        """
        Analyzes transactions to answer a specific user query.
        # REASON: Renamed from 'summarize_transactions' for clarity. This is more of a Q&A function.
        """
        if not transactions:
            return "No transactions found to analyze for your query."

        transaction_summary = self._format_transactions_for_prompt(transactions)

        prompt = f"""You are a concise financial analyst. Analyze the following transactions to answer the user's query.

TRANSACTION HISTORY:
{transaction_summary}

USER QUERY: "{user_query}"

Provide a brief, direct answer based *only* on the data provided. Keep the analysis to 2-3 sentences. Focus on key numbers and totals relevant to the query.
"""
        
        return await self._generate_analysis(prompt)

    async def get_general_summary(self, transactions: List[Dict[str, Any]], limit: int = 10) -> str:
        """
        Provides a general summary of the most recent transactions.
        # REASON: Renamed for clarity and added a 'limit' parameter for flexibility.
        """
        if not transactions:
            return "No transactions found to summarize."

        # Limit to recent transactions to manage prompt size and relevance
        recent_transactions = transactions[-limit:]
        
        transaction_summary = self._format_transactions_for_prompt(recent_transactions)
        
        total_expense = sum(t['amount'] for t in recent_transactions if t.get('transaction_type') == 'expense')
        total_income = sum(t['amount'] for t in recent_transactions if t.get('transaction_type') == 'income')

        prompt = f"""You are a concise financial analyst. Summarize the user's recent financial activity.

RECENT TRANSACTIONS ({len(recent_transactions)} of {len(transactions)} total):
{transaction_summary}

KEY STATS:
- Total Expenses Shown: Rs{total_expense:,.2f}
- Total Income Shown: Rs{total_income:,.2f}

Provide a brief, 2-3 sentence summary of spending patterns, notable transactions, and the overall financial picture from this data.
"""
        
        return await self._generate_analysis(prompt)