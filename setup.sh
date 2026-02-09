#!/bin/bash

echo "🔧 Setting up Email Auto-Replier"
echo "================================"

# Check if we're in the right directory
if [ ! -f "setup.sh" ]; then
    echo "Error: Run this from the project root directory!"
    exit 1
fi

# Check Python
if ! command -v python3 &> /dev/null; then
    echo "❌ Python3 not found. Installing..."
    sudo apt update
    sudo apt install -y python3 python3-pip python3-venv
fi

# Create virtual environment
echo "📦 Creating virtual environment..."
python3 -m venv venv

# Activate
source venv/bin/activate

# Upgrade pip
echo "⬆️  Upgrading pip..."
pip install --upgrade pip

# Install dependencies
echo "📥 Installing dependencies..."
pip install google-api-python-client google-auth-httplib2 google-auth-oauthlib python-dotenv

# Create .env if it doesn't exist
if [ ! -f ".env" ]; then
    echo "⚙️  Creating .env file..."
    cat > .env << 'ENVEOF'
# Your personal information
YOUR_NAME="Your Name"
YOUR_EMAIL="your.email@gmail.com"
YOUR_PHONE=""
YOUR_LINKEDIN=""
ENVEOF
    echo "⚠️  Please edit .env with your details!"
fi

# Create config.py if it doesn't exist
if [ ! -f "config.py" ]; then
    echo "⚙️  Creating config.py..."
    cat > config.py << 'CONFIGEOF'
import os
from dotenv import load_dotenv

load_dotenv()

# Your personal configuration
YOUR_NAME = os.getenv('YOUR_NAME', 'Your Name')
YOUR_EMAIL = os.getenv('YOUR_EMAIL', '')
DAYS_TO_SEARCH = 14
CREATE_DRAFTS = True  # Set to False for preview mode

# Signature
def get_signature():
    signature = f"Best regards,\n{YOUR_NAME}"
    if os.getenv('YOUR_PHONE'):
        signature += f"\n{os.getenv('YOUR_PHONE')}"
    if os.getenv('YOUR_LINKEDIN'):
        signature += f"\n{os.getenv('YOUR_LINKEDIN')}"
    return signature

SIGNATURE = get_signature()

# Email search settings
REJECTION_KEYWORDS = [
    'unfortunately',
    'regret to inform',
    'other candidates',
    'position has been filled',
    'not moving forward',
    'we have decided',
    'not selected',
    'candidate pool',
    'after careful consideration'
]
CONFIGEOF
fi

# Create requirements.txt
echo "📝 Creating requirements.txt..."
pip freeze > requirements.txt

echo ""
echo "✅ Setup complete!"
echo ""
echo "Next steps:"
echo "1. Edit .env with your info: nano .env"
echo "2. Add credentials.json from Google Cloud"
echo "3. Run the script: python email_replier.py"
echo ""
echo "📋 To activate the environment later:"
echo "   source venv/bin/activate"
