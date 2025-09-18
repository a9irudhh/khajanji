# Entry point for FastAPI app

from fastapi import FastAPI, Body, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from app.agents.router_agent import RouterAgent
from app.agents.transaction_agent import TransactionAgent
from app.agents.analyst_agent import AnalystAgent
from app.crew.finance_crew import FinanceCrew
from app.tools.db_tools import save_transaction, delete_last_transaction, query_transactions, ensure_user_exists
import os
import json
import logging
import asyncio

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Database connection
from app.tools.db_tools import prisma

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Handle application lifespan events"""
    # Startup
    await prisma.connect()
    logger.info("Connected to database")
    
    yield
    
    # Shutdown
    await prisma.disconnect()
    logger.info("Disconnected from database")

app = FastAPI(
    title="Khajanji Finance Bot API", 
    description="API for WhatsApp-based personal finance bot.",
    lifespan=lifespan
)

# Enable CORS for local dev and integration with WhatsApp or frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Load API keys from environment variables
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

# Validate required environment variables
if not GEMINI_API_KEY:
    raise ValueError("GEMINI_API_KEY environment variable is required")
if not TELEGRAM_BOT_TOKEN:
    raise ValueError("TELEGRAM_BOT_TOKEN environment variable is required")

# Initialize both individual agents and CrewAI-based crew
router_agent = RouterAgent(llm_api_key=GEMINI_API_KEY)
transaction_agent = TransactionAgent(llm_api_key=GEMINI_API_KEY)
analyst_agent = AnalystAgent(llm_api_key=GEMINI_API_KEY)

# CrewAI-based finance crew for advanced orchestration
finance_crew = FinanceCrew(gemini_api_key=GEMINI_API_KEY)


@app.get("/")
def root():
    return {"message": "Khajanji Finance Bot API is running."}


# Enhanced API endpoints with database integration
@app.post("/classify-intent")
async def classify_intent(message: str = Body(..., embed=True)) -> dict:
    """Classify user intent from a message."""
    intent = await router_agent.classify_intent(message)
    return {"intent": intent}


@app.post("/extract-transaction")
def extract_transaction(message: str = Body(..., embed=True)) -> dict:
    """Extract transaction details from a message."""
    data = transaction_agent.extract_transaction(message)
    return {"transaction": data}


@app.post("/save-transaction")
async def save_transaction_endpoint(
    user_phone: str = Body(...),
    transaction_data: dict = Body(...)
) -> dict:
    """Save a transaction to the database."""
    try:
        saved_transaction = await save_transaction(user_phone, transaction_data)
        return {"status": "success", "transaction": saved_transaction}
    except Exception as e:
        logger.error(f"Error saving transaction: {e}")
        return {"status": "error", "message": str(e)}


@app.post("/delete-last-transaction")
async def delete_last_transaction_endpoint(user_phone: str = Body(..., embed=True)) -> dict:
    """Delete the last transaction for a user."""
    try:
        success = await delete_last_transaction(user_phone)
        return {"status": "success" if success else "not_found", "deleted": success}
    except Exception as e:
        logger.error(f"Error deleting transaction: {e}")
        return {"status": "error", "message": str(e)}


@app.post("/query-transactions")
async def query_transactions_endpoint(
    user_phone: str = Body(...),
    date_range: str = Body(None),
    limit: int = Body(50)
) -> dict:
    """Query transactions for a user."""
    try:
        transactions = await query_transactions(user_phone, date_range, limit)
        return {"status": "success", "transactions": transactions}
    except Exception as e:
        logger.error(f"Error querying transactions: {e}")
        return {"status": "error", "message": str(e)}


@app.post("/analyze")
async def analyze(transactions: list = Body(...), user_query: str = Body(...)) -> dict:
    """Analyze transactions and return a summary based on user query."""
    summary = await analyst_agent.get_specific_analysis(transactions, user_query)
    return {"summary": summary}


@app.post("/process-message")
async def process_message(user_phone: str = Body(...), message: str = Body(...)) -> dict:
    """
    Complete message processing pipeline - classify intent and execute appropriate action.
    This endpoint simulates the full WhatsApp message flow.
    """
    try:
        # Step 1: Classify intent
        intent = await router_agent.classify_intent(message)
        
        result = {"intent": intent, "response": ""}
        
        # Step 2: Route to appropriate agent
        if intent == "log_transaction":
            transaction_data = transaction_agent.extract_transaction(message)
            
            if transaction_data and transaction_data.get("amount") and transaction_data.get("type"):
                transaction_data["raw_text"] = message
                saved_transaction = await save_transaction(user_phone, transaction_data)
                
                emoji = "💰" if transaction_data.get("type") == "income" else "💸"
                result["response"] = f"✅ {emoji} Logged: ₹{transaction_data.get('amount')} - {transaction_data.get('description', 'No description')}"
                result["transaction"] = saved_transaction
            else:
                result["response"] = "❌ I couldn't extract the transaction details. Please provide amount and type (income/expense)."
        
        elif intent == "correct_entry":
            success = await delete_last_transaction(user_phone)
            result["response"] = "✅ Last transaction deleted successfully." if success else "❌ No recent transaction found to delete."
            result["deleted"] = success
        
        elif intent in ["query_history", "analyze_history"]:
            transactions = await query_transactions(user_phone, limit=20)
            
            if intent == "query_history":
                result["response"] = await analyst_agent.get_general_summary(transactions)
            else:  # analyze_history
                result["response"] = await analyst_agent.get_specific_analysis(transactions, message)
            
            result["transactions"] = transactions
        
        else:
            result["response"] = "🤖 I can help you track expenses, income, view history, or analyze spending patterns. Try saying something like 'spent 500 on groceries' or 'show my expenses'."
        
        return {"status": "success", "result": result}
    
    except Exception as e:
        logger.error(f"Error processing message: {e}")
        return {"status": "error", "message": str(e)}


# CrewAI-Enhanced Endpoints
@app.post("/crew/process-message")
async def crew_process_message(
    user_phone: str = Body(...),
    message: str = Body(...)
) -> dict:
    """
    Process message using CrewAI-based finance crew for enhanced AI orchestration.
    This is the recommended endpoint for production use.
    """
    try:
        logger.info(f"Processing message with CrewAI: {message}")
        
        # Step 1: Classify intent using CrewAI
        intent = await finance_crew.classify_intent(message)
        logger.info(f"CrewAI classified intent: {intent}")
        
        result = {"intent": intent, "response": ""}
        
        # Step 2: Route to appropriate CrewAI workflow
        if intent == "log_transaction":
            transaction_result = await finance_crew.process_transaction(message, user_phone)
            
            if transaction_result["status"] == "success":
                transaction = transaction_result["transaction"]
                emoji = "💰" if transaction.get("type") == "income" else "💸"
                result["response"] = f"✅ {emoji} Logged: ₹{transaction.get('amount')} - {transaction.get('description', 'No description')}"
                result["transaction"] = transaction
            else:
                result["response"] = f"❌ {transaction_result.get('message', 'Could not process transaction')}"
        
        elif intent == "correct_entry":
            correction_result = await finance_crew.correct_last_entry(user_phone)
            result["response"] = correction_result["message"]
            result["deleted"] = correction_result["status"] == "success"
        
        elif intent in ["query_history", "analyze_history"]:
            analysis = await finance_crew.analyze_finances(user_phone, message)
            result["response"] = analysis
        
        else:
            result["response"] = "🤖 I can help you track expenses, income, view history, or analyze spending patterns. Try saying something like 'spent 500 on groceries' or 'show my expenses'."
        
        return {"status": "success", "result": result}
    
    except Exception as e:
        logger.error(f"Error in CrewAI processing: {e}")
        return {"status": "error", "message": str(e)}


@app.post("/crew/classify-intent")
async def crew_classify_intent(message: str = Body(..., embed=True)) -> dict:
    """Classify intent using CrewAI for enhanced accuracy."""
    try:
        intent = await finance_crew.classify_intent(message)
        return {"intent": intent}
    except Exception as e:
        logger.error(f"Error in CrewAI intent classification: {e}")
        return {"error": str(e)}


@app.post("/crew/analyze")
async def crew_analyze(
    user_phone: str = Body(...),
    query: str = Body(...)
) -> dict:
    """Analyze finances using CrewAI for deeper insights."""
    try:
        analysis = await finance_crew.analyze_finances(user_phone, query)
        return {"analysis": analysis}
    except Exception as e:
        logger.error(f"Error in CrewAI analysis: {e}")
        return {"error": str(e)}


# Telegram Bot Webhook Endpoints
@app.get("/webhook/telegram")
async def telegram_webhook_info():
    """Get webhook information for Telegram bot"""
    return {"message": "Telegram webhook endpoint is ready", "bot": "khajanji_bot"}


@app.post("/webhook/telegram")
async def handle_telegram_message(request: Request):
    """Handle incoming Telegram messages"""
    try:
        body = await request.json()
        logger.info(f"Received Telegram webhook: {body}")
        
        # Extract message details from Telegram webhook payload
        if "message" in body:
            message = body["message"]
            await process_telegram_message(message)
        
        return {"ok": True}
    
    except Exception as e:
        logger.error(f"Error processing Telegram message: {e}")
        return {"ok": False, "error": str(e)}


@app.post("/telegram-webhook")
async def telegram_webhook_alias(request: Request):
    """Alias for /webhook/telegram to handle incoming Telegram messages"""
    return await handle_telegram_message(request)


async def process_telegram_message(message: dict):
    """Process individual Telegram message using our agents"""
    try:
        user_id = str(message.get("from", {}).get("id", ""))
        user_name = message.get("from", {}).get("first_name", "User")
        message_text = message.get("text", "")
        chat_id = message.get("chat", {}).get("id")
        
        if not message_text or not chat_id:
            return
        
        logger.info(f"Processing message from {user_name} ({user_id}): {message_text}")
        
        # Use CrewAI finance crew for processing
        response_text = await process_message_with_crew(user_id, message_text)
        
        # Send response back to Telegram
        await send_telegram_message(chat_id, response_text)
        
    except Exception as e:
        logger.error(f"Error processing Telegram message: {e}")


async def process_message_with_crew(user_id: str, message_text: str) -> str:
    """Process message using individual agents (fallback from CrewAI)"""
    import asyncio
    try:
        # Step 1: Classify intent using our working router agent (async)
        intent = await router_agent.classify_intent(message_text)
        logger.info(f"Classified intent: {intent}")

        if intent == "start":
            # Special handling for /start - ensure user exists in database
            try:
                await ensure_user_exists(user_id)
                logger.info(f"User {user_id} ensured in database")
            except Exception as e:
                logger.error(f"Error ensuring user exists: {e}")
            return (
                "Hi! I'm Khajanji, your personal finance bot.\n\n"
                "I can help you:\n"
                "- Track expenses: 'spent 500 on groceries'\n"
                "- Record income: 'earned 2000 from freelance'\n"
                "- View history: 'show my expenses'\n"
                "- Get insights: 'analyze my spending'\n"
                "- Correct entries: 'delete last transaction'\n\n"
                "Try sending me a transaction!"
            )

        elif intent == "log_transaction":
            transaction_data = await transaction_agent.extract_transaction(message_text)
            if transaction_data and transaction_data.amount and transaction_data.type:
                # Convert Pydantic model to dict for save_transaction
                transaction_dict = transaction_data.model_dump()
                transaction_dict["raw_text"] = message_text
                saved_transaction = await save_transaction(user_id, transaction_dict)
                emoji = "Income" if transaction_data.type == "income" else "Expense"
                return f"Logged: {emoji} Rs{transaction_data.amount} - {transaction_data.description}"
            else:
                return "Could not extract transaction details. Please provide amount and type (income/expense)."

        elif intent == "correct_entry":
            success = await delete_last_transaction(user_id)
            return "Last transaction deleted successfully." if success else "No recent transaction found to delete."

        elif intent in ["query_history", "analyze_history"]:
            transactions = await query_transactions(user_id, None, 20)
            if intent == "query_history":
                return await analyst_agent.get_general_summary(transactions)
            else:  # analyze_history
                return await analyst_agent.get_specific_analysis(transactions, message_text)

        else:
            # For unknown intents, show help message
            return (
                "I didn't understand that. I can help you:\n\n"
                "- Track expenses: 'spent 500 on groceries'\n"
                "- Record income: 'earned 2000 from freelance'\n"
                "- View history: 'show my expenses'\n"
                "- Get insights: 'analyze my spending'\n"
                "- Correct entries: 'delete last transaction'\n\n"
                "Try sending me a transaction!"
            )
    except Exception as e:
        logger.error(f"Error in message processing: {e}")
        return f"Sorry, I encountered an error: {str(e)}"


async def send_telegram_message(chat_id: int, text: str):
    """Send a message to Telegram chat"""
    import aiohttp
    
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    data = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "Markdown"
    }
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(url, json=data) as response:
                if response.status == 200:
                    logger.info(f"Message sent successfully to chat {chat_id}")
                else:
                    logger.error(f"Failed to send message: {response.status}")
    except Exception as e:
        logger.error(f"Error sending Telegram message: {e}")


# Telegram Bot Management Endpoints
@app.post("/setup-telegram-webhook")
async def setup_telegram_webhook(webhook_url: str = Body(..., embed=True)):
    """Set up the Telegram webhook"""
    import aiohttp
    
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/setWebhook"
    data = {"url": f"{webhook_url}/webhook/telegram"}
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(url, json=data) as response:
                result = await response.json()
                if result.get("ok"):
                    return {"status": "success", "message": "Webhook set up successfully", "webhook_url": f"{webhook_url}/webhook/telegram"}
                else:
                    return {"status": "error", "message": result.get("description", "Failed to set webhook")}
    except Exception as e:
        return {"status": "error", "message": str(e)}


@app.get("/telegram-bot-info")
async def get_telegram_bot_info():
    """Get information about the Telegram bot"""
    import aiohttp
    
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/getMe"
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url) as response:
                result = await response.json()
                if result.get("ok"):
                    bot_info = result.get("result", {})
                    return {
                        "status": "success",
                        "bot": {
                            "username": bot_info.get("username"),
                            "first_name": bot_info.get("first_name"),
                            "id": bot_info.get("id"),
                            "is_bot": bot_info.get("is_bot")
                        }
                    }
                else:
                    return {"status": "error", "message": "Failed to get bot info"}
    except Exception as e:
        return {"status": "error", "message": str(e)}


@app.post("/send-telegram-message")
async def send_telegram_message_endpoint(
    chat_id: int = Body(...),
    message: str = Body(...)
):
    """Send a message to a specific Telegram chat"""
    try:
        await send_telegram_message(chat_id, message)
        return {"status": "success", "message": "Message sent"}
    except Exception as e:
        return {"status": "error", "message": str(e)}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
