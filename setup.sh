#!/bin/bash
# Setup script for ETF FastMCP Server

set -e

echo "🚀 Setting up ETF FastMCP Server..."

# Get the directory where the script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

# Set Python 3.13 using pyenv
echo "🐍 Setting Python 3.13 via pyenv..."
pyenv local 3.13

# Create virtual environment with Python 3.13
echo "📦 Creating virtual environment with Python 3.13..."
python3 -m venv venv

# Activate virtual environment
echo "🔌 Activating virtual environment..."
source venv/bin/activate

# Upgrade pip
echo "⬆️  Upgrading pip..."
pip install --upgrade pip

# Install dependencies
echo "📥 Installing dependencies..."
pip install -r requirements.txt

# Make server executable
echo "🔧 Making server executable..."
chmod +x server.py

echo ""
echo "✅ Setup complete!"
echo ""
echo "📝 Next steps:"
echo "1. Activate the virtual environment:"
echo "   source venv/bin/activate"
echo ""
echo "2. Add to your MCP settings (~/.bob/settings/mcp_settings.json):"
echo '   {'
echo '     "mcpServers": {'
echo '       "etf-fastmcp": {'
echo "         \"command\": \"$SCRIPT_DIR/venv/bin/python\","
echo "         \"args\": [\"$SCRIPT_DIR/server.py\"]"
echo '       }'
echo '     }'
echo '   }'
echo ""
echo "3. Restart your MCP client to load the server"
echo ""
echo "🎉 Happy trading!"

