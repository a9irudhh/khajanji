# File: app/crew/finance_crew.py

from crewai import Agent, Task, Crew, Process
from app.llm.llm_client import GeminiClient
# CORRECT IMPORT: Import the tools, not the old sync functions
from app.tools.crew_tools import save_transaction_tool, query_transactions_tool, delete_last_transaction_tool
import logging

class FinanceCrew:
    def __init__(self, gemini_api_key: str):
        self.llm = GeminiClient(api_key=gemini_api_key)
        self._setup_agents_and_tools()

    def _setup_agents_and_tools(self):
        """Initializes agents with their roles, backstories, LLM, and tools."""
        
        self.router_agent = Agent(
            role="Intent Classifier",
            goal="Accurately classify user messages into a single, predefined financial intent.",
            backstory="You are a hyper-efficient NLP model, trained to understand financial queries and categorize them with perfect accuracy. You only respond with the single category name.",
            llm=self.llm,
            verbose=True
        )

        self.transaction_agent = Agent(
            role="Transaction Data Extractor",
            goal="Extract transaction details from messages and use tools to save the data.",
            backstory="You are a meticulous data processor. Your job is to extract transaction details, format them as JSON, and use the provided tool to save the transaction.",
            llm=self.llm,
            tools=[save_transaction_tool], # Give the agent its tool
            verbose=True
        )

        self.analyst_agent = Agent(
            role="Financial Analyst",
            goal="Use tools to fetch transaction data and provide insightful financial analysis based on user queries.",
            backstory="You are a skilled financial advisor. You use data tools to analyze spending patterns and help users understand their financial habits in a conversational way.",
            llm=self.llm,
            tools=[query_transactions_tool], # Give the agent its tool
            verbose=True
        )
        
        self.corrector_agent = Agent(
            role="Transaction Corrector",
            goal="Use the provided tool to delete the user's last transaction entry upon request.",
            backstory="You are a reliable assistant. When a user makes a mistake, your sole job is to use your tool to delete their last entry swiftly and confirm completion.",
            llm=self.llm,
            tools=[delete_last_transaction_tool], # Give the agent its tool
            verbose=True
        )

    async def _run_crew(self, task: Task, agents: list) -> str:
        """Helper function to run a crew asynchronously."""
        crew = Crew(
            agents=agents,
            tasks=[task],
            verbose=2,
            process=Process.sequential
        )
        # Since crew.kickoff() is synchronous, we run it in a thread
        return await asyncio.to_thread(crew.kickoff)

    async def classify_intent(self, message: str) -> str:
        """Classify user intent using a dedicated CrewAI task."""
        task = Task(
            description=f"Classify the user's message: '{message}'. Respond with ONLY the intent name from this list: log_transaction, query_history, analyze_history, correct_entry.",
            agent=self.router_agent,
            expected_output="One of: log_transaction, query_history, analyze_history, correct_entry"
        )
        result = await self._run_crew(task, [self.router_agent])
        # Simple validation
        valid_intents = ["log_transaction", "query_history", "analyze_history", "correct_entry"]
        if result.strip().lower() in valid_intents:
            return result.strip().lower()
        return "unknown" # Fallback

    async def process_transaction(self, message: str, user_phone: str) -> str:
        """Extract and save a transaction using an agent with tools."""
        task = Task(
            description=f"Extract transaction details (type, amount, description) from the message: '{message}'. Then, use the 'Save Transaction Tool' to save this data for user '{user_phone}'. Format the extracted details as a valid JSON string for the tool.",
            agent=self.transaction_agent,
            expected_output="A confirmation message of the successful save operation from the tool."
        )
        return await self._run_crew(task, [self.transaction_agent])

    async def analyze_finances(self, user_phone: str, query: str) -> str:
        """Analyze finances using an agent with tools."""
        task = Task(
            description=f"First, use the 'Query Transactions Tool' to get the transaction history for user '{user_phone}' for the date range '{query}'. Then, analyze the retrieved data to answer the user's specific query: '{query}'. Provide a friendly, comprehensive analysis suitable for WhatsApp.",
            agent=self.analyst_agent,
            expected_output="A conversational and insightful financial analysis."
        )
        return await self._run_crew(task, [self.analyst_agent])

    async def correct_last_entry(self, user_phone: str) -> str:
        """Delete the last transaction using an agent with tools."""
        task = Task(
            description=f"The user wants to delete their last transaction. Use the 'Delete Last Transaction Tool' for user '{user_phone}' to perform this action.",
            agent=self.corrector_agent,
            expected_output="A confirmation message from the tool indicating success or failure."
        )
        return await self._run_crew(task, [self.corrector_agent])