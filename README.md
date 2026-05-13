# ETF Analysis FastMCP Server

A modern Model Context Protocol (MCP) server built with FastMCP that provides tools for analyzing Indian ETFs with technical indicators and integrated order placement via Kite Zerodha.

## Features

### Analysis Tools
- **analyze_etf**: Analyze a single ETF with RSI and Supertrend indicators
- **analyze_multiple_etfs**: Analyze multiple ETFs at once
- **find_buy_opportunities**: Find ETFs meeting specific buy criteria

### Order Placement Tools (Kite Integration)
- **place_order_for_etf**: Place a buy order for a specific ETF
- **place_orders_for_opportunities**: Automatically place orders for all buy opportunities
- **get_kite_holdings**: Fetch current holdings from your Kite Zerodha account

## What's New in FastMCP Version

This version uses **FastMCP**, a modern, simplified framework for building MCP servers with:
- ✨ Cleaner, more Pythonic API using decorators
- 🚀 Automatic type validation and schema generation
- 📝 Better documentation from docstrings
- 🔧 Simpler setup and configuration
- ⚡ Improved performance and reliability

## Installation

### Prerequisites
- Python 3.13 (required for pandas-ta compatibility)
- pyenv (recommended for Python version management)

### Quick Setup

Run the automated setup script:
```bash
cd "/Users/durgadas/Documents/IBM Bob/MCP/etf-fastmcp-server"
./setup.sh
```

The script will:
- Set Python 3.13 using pyenv
- Create a virtual environment
- Install all dependencies
- Make the server executable

### Manual Installation

1. Set Python 3.13:
```bash
cd "/Users/durgadas/Documents/IBM Bob/MCP/etf-fastmcp-server"
pyenv local 3.13
```

2. Create a virtual environment:
```bash
python3 -m venv venv
source venv/bin/activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Make the server executable:
```bash
chmod +x server.py
```

## Configuration

### Bob MCP Settings

Add to your MCP settings file (`~/.bob/settings/mcp_settings.json`):

```json
{
  "mcpServers": {
    "etf-fastmcp": {
      "type": "stdio",
      "command": "/Users/durgadas/Documents/IBM Bob/MCP/etf-fastmcp-server/venv/bin/python",
      "args": ["/Users/durgadas/Documents/IBM Bob/MCP/etf-fastmcp-server/server.py"],
      "env": {},
      "alwaysAllow": []
    },
    "kite": {
      "type": "sse",
      "url": "https://mcp.kite.trade/mcp"
    }
  }
}
```

**Important Notes**:
- The `"type": "stdio"` field is required for local servers to prevent configuration override
- The `"type": "sse"` field is required for remote SSE-based servers like Kite
- The ETF FastMCP server integrates with the Kite MCP server for order placement

### MCP Server Types

This project uses two types of MCP servers:

1. **ETF FastMCP Server** (stdio):
   - Local server running on your machine
   - Provides ETF analysis tools
   - Communicates via standard input/output

2. **Kite MCP Server** (sse):
   - Remote server hosted by Zerodha
   - Provides trading platform integration
   - Communicates via Server-Sent Events over HTTPS

### Project Configuration

A reference configuration is also available in `mcp_config.json` in the project root. You can use this as a backup or reference for the correct configuration format.

## Usage

Once configured, you can use the following tools:

### analyze_etf
Analyze a single ETF:
```python
analyze_etf(symbol="NIFTYBEES.NS")
```

### analyze_multiple_etfs
Analyze multiple ETFs:
```python
analyze_multiple_etfs(symbols=["NIFTYBEES.NS", "GOLDBEES.NS", "BANKBEES.NS"])
```

### find_buy_opportunities
Find ETFs meeting buy criteria:
```python
find_buy_opportunities(
    symbols=["NIFTYBEES.NS", "GOLDBEES.NS", "BANKBEES.NS"],
    min_fall_pct=-1.5,
    min_rsi=50,
    require_st_green=True
)
```

### place_order_for_etf
Place a buy order for a specific ETF:
```python
# Using investment amount
place_order_for_etf(symbol="NIFTYBEES.NS", amount=10000)

# Or specify quantity directly
place_order_for_etf(
    symbol="NIFTYBEES.NS",
    quantity=50,
    order_type="MARKET",
    product="CNC"
)
```

### place_orders_for_opportunities
Automatically place orders for all buy opportunities:
```python
place_orders_for_opportunities(
    total_amount=50000,
    min_fall_pct=-2.0,
    min_rsi=50,
    require_st_green=True
)
```

**Safety Guardrails**:
- Default amount: ₹1,000 (when not specified)
- Any amount allowed: You can specify any amount including ₹500
- **Approval required**: For amounts ≥ ₹2,500, the tool will return an approval request instead of placing orders

**Approval Workflow**:
1. If amount < ₹2,500: Orders placed immediately
2. If amount ≥ ₹2,500: Returns `approval_required` status with details
3. After approval: Use `confirm_and_place_orders` with the same parameters

Example with approval:
```python
# Step 1: Initial request (amount >= 2500)
result = place_orders_for_opportunities(total_amount=5000)
# Returns: {"status": "approval_required", "approval_prompt": "..."}

# Step 2: After user approval, confirm and proceed
result = confirm_and_place_orders(total_amount=5000)
# Proceeds with order placement
```

This will:
1. Find all ETFs meeting buy criteria
2. Distribute the total amount equally across opportunities
3. Place market orders for each ETF

### confirm_and_place_orders
Confirm and proceed with order placement after approval:
```python
confirm_and_place_orders(
    total_amount=5000,
    min_fall_pct=-2.0,
    min_rsi=50,
    require_st_green=True
)
```

**Important**: Only use this tool after receiving `approval_required` status and obtaining user approval.

### get_kite_holdings
Fetch your current holdings from Kite Zerodha:
```python
get_kite_holdings()
```

This will return:
- List of all holdings in your account
- Quantity held for each instrument
- Average purchase price
- Current LTP (Last Traded Price)
- Profit/Loss for each holding
- Total portfolio value and P&L

## Technical Indicators

- **LTP**: Last Traded Price
- **Fall %**: Percentage change from previous close
- **RSI**: Relative Strength Index (14-period)
- **EMA 20**: 20-period Exponential Moving Average
- **EMA 50**: 50-period Exponential Moving Average
- **Supertrend**: Trend indicator (10-period, 3x multiplier)

## Buy Criteria

The `find_buy_opportunities` tool uses the following criteria:

### Required Conditions (ALL must be met):
1. **Price Above EMA 20**: Current price must be above the 20-period EMA
2. **Price Above EMA 50**: Current price must be above the 50-period EMA
3. **RSI > 50**: Relative Strength Index must be greater than 50
4. **Super Trend Green**: Super Trend indicator must be in bullish state
5. **Fall Percentage**: Minimum 2% or more price decline (configurable)

## Kite Integration

This server integrates with the Kite MCP server to enable direct order placement. Make sure you have:

1. The Kite MCP server configured and accessible
2. Valid Kite API credentials
3. Logged in to Kite (use the `login` tool from Kite MCP if needed)

### Symbol Mapping

The server automatically converts Yahoo Finance symbols to Kite format:
- `NIFTYBEES.NS` → `NSE:NIFTYBEES`
- `GOLDBEES.NS` → `NSE:GOLDBEES`
- etc.

## Default Watchlist

The system uses a predefined watchlist:
- **INFRABEES.NS** - Infrastructure ETF
- **PSUBNKBEES.NS** - PSU Bank ETF
- **NIFTYBEES.NS** - Nifty 50 ETF
- **GOLDBEES.NS** - Gold ETF
- **SILVER1.NS** - Silver ETF
- **CPSEETF.NS** - CPSE ETF
- **ITBEES.NS** - IT ETF

## Development

### Running Tests
```bash
pip install -e ".[dev]"
pytest
```

### Running the Server Directly
```bash
python server.py
```

## Differences from Original MCP Server

| Feature | Original MCP | FastMCP |
|---------|-------------|---------|
| Framework | `mcp.server` | `fastmcp` |
| Tool Definition | Manual `Tool()` objects | `@mcp.tool()` decorator |
| Type Validation | Manual | Automatic from type hints |
| Schema Generation | Manual | Automatic from docstrings |
| Code Complexity | Higher | Lower |
| Boilerplate | More | Less |

## Migration from Original Server

If you're migrating from the original `etf-analysis-server`, the functionality is identical. Simply:
1. Update your MCP settings to point to this server
2. All existing tool calls will work the same way
3. Enjoy the improved performance and maintainability

## Troubleshooting

### Import Errors
If you see import errors, ensure all dependencies are installed:
```bash
pip install fastmcp yfinance pandas pandas-ta httpx
```

### Kite Connection Issues
If Kite orders fail:
1. Check that the Kite MCP server is running
2. Verify you're logged in to Kite
3. Check your API credentials

### Data Fetch Errors
If ETF data fetch fails:
- Verify the symbol format (should end with `.NS` for NSE)
- Check your internet connection
- Try a different symbol to isolate the issue

## License

MIT

## Support

For issues or questions, please refer to the FastMCP documentation or create an issue in the project repository.