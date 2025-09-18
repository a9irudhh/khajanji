# 🤖 Khajanji Finance Bot

An AI-powered personal finance bot for Telegram built with CrewAI, Google Gemini 2.5 Pro, and FastAPI.

## ✨ Features

- 💰 **Smart Transaction Logging**: Just tell the bot "spent 500 on groceries" and it will automatically extract and save the transaction
- 📊 **Financial Analysis**: Get insights about your spending patterns with natural language queries
- 🗑️ **Easy Corrections**: Delete or modify recent transactions with simple commands
- 🔍 **Transaction History**: Query your transaction history with date filters
- 🧠 **AI-Powered Intent Recognition**: Uses Google Gemini 2.5 Pro to understand what you want to do
- 🤝 **CrewAI Agent Orchestration**: Multiple specialized AI agents work together to process your requests

## Quick Start

### Prerequisites

- Python 3.12+
- PostgreSQL database
- Google Gemini API key
- Telegram bot token

### Installation

1. **Clone and setup**:
   ```bash
   cd /home/a9irudh/Documents/dev/khajanji
   python -m venv khajanji
   source khajanji/bin/activate
   pip install -r requirements.txt
   ```

2. **Configure environment**:
   ```bash
   cp .env.example .env
   # Edit .env with your API keys and database URL
   ```

3. **Setup database**:
   ```bash
   # Make sure PostgreSQL is running
   prisma generate
   prisma db push
   ```

4. **Start the bot**:
   ```bash
   ./start.sh
   # Or manually: uvicorn app.main:app --reload
   ```

## Usage

### Chat with the Bot

Start a conversation with [@khajanji_bot](https://t.me/khajanji_bot) on Telegram:

**Logging Transactions:**
- "spent 500 on groceries"
- "earned 2000 from freelance"
- "paid 1200 for rent"

**Querying History:**
- "show my transactions"
- "what did I spend this month?"
- "my expenses from last week"

**Getting Analysis:**
- "analyze my spending"
- "where do I spend the most?"
- "financial summary"

**Making Corrections:**
- "delete last transaction"
- "remove that entry"

## 🧪 Testing

Run the test suite:
```bash
python test_bot.py
```

## Bot Information

- **Telegram Bot**: [@khajanji_bot](https://t.me/khajanji_bot)
- **Bot Token**: Configured via environment variables (see `.env.example`)

## Technology Stack

- **Backend**: FastAPI, Python 3.12
- **AI Framework**: CrewAI for agent orchestration
- **LLM**: Google Gemini 2.5 Pro
- **Database**: PostgreSQL with Prisma ORM
- **Messaging**: Telegram Bot API
main.py             # FastAPI entry point
scripts/            # Utility scripts
requirements.txt    # Python dependencies
.env.example        # Environment variables
```

## Setup
1. Create a virtual environment and activate it.
2. Install dependencies: `pip install -r requirements.txt`
3. Copy `.env.example` to `.env` and fill in your secrets.
4. Run the app: `python app/main.py`

## License
MIT
