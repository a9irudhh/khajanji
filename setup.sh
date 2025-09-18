#!/bin/bash
# Script to set up Telegram webhook using ngrok

echo "🤖 Setting up Telegram webhook for Khajanji Finance Bot..."

# Check if .env file exists
if [ ! -f .env ]; then
    echo "❌ .env file not found. Please create it with TELEGRAM_BOT_TOKEN"
    exit 1
fi

# Load environment variables
source .env

if [ -z "$TELEGRAM_BOT_TOKEN" ]; then
    echo "❌ TELEGRAM_BOT_TOKEN not found in .env file"
    exit 1
fi

# Start ngrok in background and capture the URL
echo "🌐 Starting ngrok to expose port 8000..."
ngrok http 8000 --log=stdout > ngrok.log &
NGROK_PID=$!

# Wait a moment for ngrok to start
sleep 3

# Get the public URL from ngrok
WEBHOOK_URL=$(curl -s http://localhost:4040/api/tunnels | python3 -c "
import sys, json
try:
    data = json.load(sys.stdin)
    for tunnel in data['tunnels']:
        if tunnel['proto'] == 'https':
            print(tunnel['public_url'] + '/webhook/telegram')
            break
except:
    print('ERROR')
")

if [ "$WEBHOOK_URL" = "ERROR" ] || [ -z "$WEBHOOK_URL" ]; then
    echo "❌ Failed to get ngrok URL. Make sure ngrok is running."
    kill $NGROK_PID 2>/dev/null
    exit 1
fi

echo "✅ Ngrok URL: $WEBHOOK_URL"

# Set the webhook
echo "📡 Setting Telegram webhook..."
RESPONSE=$(curl -s -X POST "https://api.telegram.org/bot$TELEGRAM_BOT_TOKEN/setWebhook" \
    -H "Content-Type: application/json" \
    -d "{\"url\": \"$WEBHOOK_URL\"}")

# Check if webhook was set successfully
if echo "$RESPONSE" | grep -q '"ok":true'; then
    echo "✅ Webhook set successfully!"
    echo "🔗 Webhook URL: $WEBHOOK_URL"
    echo ""
    echo "🎉 Your bot is now ready!"
    echo "📱 Try sending /start to your bot: https://t.me/khajanji_bot"
    echo ""
    echo "⚠️  Keep this terminal open - ngrok is running in background"
    echo "   To stop: kill $NGROK_PID"
    echo ""
    echo "📊 Monitor ngrok traffic at: http://localhost:4040"
else
    echo "❌ Failed to set webhook. Response:"
    echo "$RESPONSE"
    kill $NGROK_PID 2>/dev/null
    exit 1
fi

# Wait for user input to keep ngrok running
echo "Press Ctrl+C to stop ngrok and remove webhook..."
trap "echo '🛑 Stopping ngrok and removing webhook...'; curl -s -X POST \"https://api.telegram.org/bot$TELEGRAM_BOT_TOKEN/deleteWebhook\"; kill $NGROK_PID 2>/dev/null; exit" INT

# Keep the script running
while true; do
    sleep 1
done
