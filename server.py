#!/usr/bin/env python3
"""
ETF Analysis FastMCP Server

Provides tools for analyzing Indian ETFs with technical indicators
and integration with Kite for order placement.
"""

import asyncio
import logging
from typing import Any, Optional

import yfinance as yf
import pandas_ta as ta
from fastmcp import FastMCP
from mcp.client.stdio import stdio_client, StdioServerParameters
from mcp.client.session import ClientSession

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s"
)
logger = logging.getLogger("etf-fastmcp-server")

# Create FastMCP server instance
mcp = FastMCP("etf-analysis-server")

# Default watchlist for buy opportunities
DEFAULT_WATCHLIST = [
    "INFRABEES.NS",
    "PSUBNKBEES.NS",
    "NIFTYBEES.NS",
    "GOLDBEES.NS",
    "SILVER1.NS",
    "CPSEETF.NS",
    "ITBEES.NS"
]

# Symbol mapping from Yahoo Finance to Kite format
SYMBOL_MAPPING = {
    "INFRABEES.NS": "NSE:INFRABEES",
    "PSUBNKBEES.NS": "NSE:PSUBNKBEES",
    "NIFTYBEES.NS": "NSE:NIFTYBEES",
    "GOLDBEES.NS": "NSE:GOLDBEES",
    "SILVER1.NS": "NSE:SILVER1",
    "CPSEETF.NS": "NSE:CPSEETF",
    "ITBEES.NS": "NSE:ITBEES"
}

# Global Kite client session
kite_session: Optional[ClientSession] = None


async def get_kite_session() -> Optional[ClientSession]:
    """Get or create Kite MCP client session."""
    global kite_session
    
    if kite_session is not None:
        logger.info("Reusing existing Kite MCP session")
        return kite_session
    
    try:
        logger.info("Creating Kite MCP session")
        # Connect to Kite MCP server
        server_params = StdioServerParameters(
            command="npx",
            args=["mcp-remote", "https://mcp.kite.trade/mcp"],
            env=None
        )
        
        stdio_transport = await stdio_client(server_params)
        stdio, write = stdio_transport
        kite_session = ClientSession(stdio, write)
        await kite_session.initialize()
        
        logger.info("Connected to Kite MCP server")
        return kite_session
    except Exception as e:
        logger.error(f"Failed to connect to Kite MCP server: {e}")
        return None


def convert_symbol_to_kite(yahoo_symbol: str) -> str:
    """Convert Yahoo Finance symbol to Kite format."""
    return SYMBOL_MAPPING.get(yahoo_symbol, yahoo_symbol.replace(".NS", ""))


async def place_kite_order(
    symbol: str,
    quantity: int,
    amount: Optional[float] = None,
    order_type: str = "MARKET",
    product: str = "CNC"
) -> dict[str, Any]:
    """
    Place an order via Kite MCP server.
    
    Args:
        symbol: Yahoo Finance symbol (e.g., 'NIFTYBEES.NS')
        quantity: Number of units to buy (if amount not specified)
        amount: Investment amount in INR (will calculate quantity if provided)
        order_type: Order type (MARKET, LIMIT, etc.)
        product: Product type (CNC, MIS, NRML)
    
    Returns:
        Order placement result
    """
    session = await get_kite_session()
    if not session:
        return {"error": "Failed to connect to Kite MCP server"}
    
    try:
        logger.info(
            f"Placing Kite order request for {symbol} | quantity={quantity} | amount={amount} | "
            f"order_type={order_type} | product={product}"
        )
        # Convert symbol to Kite format
        kite_symbol = convert_symbol_to_kite(symbol)
        
        # If amount is specified, calculate quantity based on LTP
        if amount:
            etf_data = fetch_etf_data(symbol)
            if "error" in etf_data:
                return {"error": f"Failed to fetch ETF data: {etf_data['error']}"}
            
            ltp = etf_data["ltp"]
            quantity = int(amount / ltp)
            logger.info(f"Calculated quantity for {symbol} from amount {amount}: ltp={ltp}, quantity={quantity}")
            
            if quantity == 0:
                return {"error": f"Amount {amount} is too small. LTP is {ltp}"}
        
        # Extract exchange and tradingsymbol
        parts = kite_symbol.split(":")
        exchange = parts[0] if len(parts) > 1 else "NSE"
        tradingsymbol = parts[1] if len(parts) > 1 else kite_symbol
        
        logger.info(f"Submitting order to Kite | exchange={exchange} | tradingsymbol={tradingsymbol}")
        # Place order via Kite MCP
        result = await session.call_tool(
            "place_order",
            arguments={
                "variety": "regular",
                "exchange": exchange,
                "tradingsymbol": tradingsymbol,
                "transaction_type": "BUY",
                "quantity": quantity,
                "product": product,
                "order_type": order_type
            }
        )
        
        logger.info(f"Order request completed for {symbol}")
        return {
            "status": "success",
            "symbol": symbol,
            "kite_symbol": kite_symbol,
            "quantity": quantity,
            "order_type": order_type,
            "product": product,
            "result": result
        }
    except Exception as e:
        logger.error(f"Error placing order: {e}")
        return {"error": str(e), "symbol": symbol}


def fetch_etf_data(symbol: str) -> dict[str, Any]:
    """
    Fetch ETF data and calculate technical indicators.
    
    Args:
        symbol: ETF symbol (e.g., 'NIFTYBEES.NS')
    
    Returns:
        Dictionary with ETF metrics or error
    """
    try:
        logger.info(f"Fetching ETF data for {symbol}")
        df = yf.download(symbol, period="60d", interval="1d", progress=False)
        if df.empty:
            logger.warning(f"No ETF data available for {symbol}")
            return {"error": f"No data available for {symbol}"}
        
        # Flatten columns and calculate indicators
        df.columns = [c[0] if isinstance(c, tuple) else c for c in df.columns]
        df['RSI'] = ta.rsi(df['Close'], length=14)
        df['EMA_20'] = ta.ema(df['Close'], length=20)
        df['EMA_50'] = ta.ema(df['Close'], length=50)
        st = ta.supertrend(df['High'], df['Low'], df['Close'], length=10, multiplier=3)
        df = df.join(st)
        
        ltp = df['Close'].iloc[-1]
        prev_close = df['Close'].iloc[-2]
        
        # Find the Supertrend direction column
        st_direction_col = None
        for col in df.columns:
            if 'SUPERTd' in col or 'SUPERT_' in col:
                st_direction_col = col
                break
        
        is_st_green = False
        if st_direction_col:
            is_st_green = df[st_direction_col].iloc[-1] == 1
        
        ema_20 = df['EMA_20'].iloc[-1]
        ema_50 = df['EMA_50'].iloc[-1]
        price_above_ema20 = ltp > ema_20
        price_above_ema50 = ltp > ema_50
        
        logger.info(
            f"ETF analysis complete for {symbol} | ltp={round(float(ltp), 2)} | "
            f"fall_pct={round(((ltp - prev_close) / prev_close) * 100, 2)} | "
            f"rsi={round(float(df['RSI'].iloc[-1]), 2)} | st_green={bool(is_st_green)}"
        )
        return {
            "symbol": symbol,
            "ltp": round(float(ltp), 2),
            "prev_close": round(float(prev_close), 2),
            "fall_pct": round(((ltp - prev_close) / prev_close) * 100, 2),
            "rsi": round(float(df['RSI'].iloc[-1]), 2),
            "ema_20": round(float(ema_20), 2),
            "ema_50": round(float(ema_50), 2),
            "price_above_ema20": bool(price_above_ema20),
            "price_above_ema50": bool(price_above_ema50),
            "is_st_green": bool(is_st_green),
            "status": "success"
        }
    except Exception as e:
        logger.error(f"Error fetching data for {symbol}: {e}")
        return {"error": str(e), "symbol": symbol}


@mcp.tool()
def analyze_etf(symbol: str) -> dict[str, Any]:
    """
    Analyze a single ETF with technical indicators (RSI, Supertrend).
    
    Args:
        symbol: ETF symbol (e.g., 'NIFTYBEES.NS' for NSE-listed ETFs)
    
    Returns:
        Dictionary with LTP, price change %, RSI value, and Supertrend status
    """
    return fetch_etf_data(symbol)


@mcp.tool()
def analyze_multiple_etfs(symbols: list[str]) -> list[dict[str, Any]]:
    """
    Analyze multiple ETFs and return their technical indicators.
    
    Args:
        symbols: List of ETF symbols (e.g., ['NIFTYBEES.NS', 'GOLDBEES.NS'])
    
    Returns:
        List of dictionaries with analysis results for each ETF
    """
    results = []
    for symbol in symbols:
        result = fetch_etf_data(symbol)
        results.append(result)
    return results


@mcp.tool()
def find_buy_opportunities(
    symbols: Optional[list[str]] = None,
    min_fall_pct: float = -2.0,
    min_rsi: float = 50,
    require_st_green: bool = True
) -> dict[str, Any]:
    """
    Find ETFs from the watchlist that meet buy criteria.
    
    Criteria:
    - Price above EMA 20 & EMA 50
    - RSI > 50
    - Supertrend Green
    - Optional Fall % threshold
    
    Args:
        symbols: List of ETF symbols to analyze (optional, uses default watchlist if not provided)
        min_fall_pct: Minimum fall percentage (default: -2.0, meaning 2% or more decline)
        min_rsi: Minimum RSI value (default: 50)
        require_st_green: Require Supertrend to be green (default: true)
    
    Returns:
        Dictionary with ranked list of buy opportunities
    """
    if symbols is None:
        symbols = DEFAULT_WATCHLIST
    
    logger.info(
        f"Finding buy opportunities | symbols={symbols} | min_fall_pct={min_fall_pct} | "
        f"min_rsi={min_rsi} | require_st_green={require_st_green}"
    )
    
    candidates = []
    for symbol in symbols:
        result = fetch_etf_data(symbol)
        if "error" in result:
            continue
        
        # Apply criteria: Price above EMA 20 & 50, RSI > 50, ST green, and optional fall %
        meets_criteria = (
            result.get("price_above_ema20", False) and
            result.get("price_above_ema50", False) and
            result["rsi"] > min_rsi and
            (not require_st_green or result["is_st_green"]) and
            result["fall_pct"] <= min_fall_pct
        )
        
        if meets_criteria:
            candidates.append(result)
    
    # Sort by deepest fall (best entry point)
    candidates.sort(key=lambda x: x["fall_pct"])
    logger.info(f"Buy opportunity scan complete | matches={len(candidates)}")
    
    return {
        "opportunities": candidates,
        "count": len(candidates),
        "criteria": {
            "min_fall_pct": min_fall_pct,
            "min_rsi": min_rsi,
            "require_st_green": require_st_green
        }
    }


@mcp.tool()
async def place_order_for_etf(
    symbol: str,
    quantity: Optional[int] = None,
    amount: Optional[float] = None,
    order_type: str = "MARKET",
    product: str = "CNC"
) -> dict[str, Any]:
    """
    Place a buy order for an ETF via Kite Zerodha.
    
    You can specify either quantity or investment amount.
    If amount is provided, quantity will be calculated based on current LTP.
    
    Args:
        symbol: ETF symbol in Yahoo Finance format (e.g., 'NIFTYBEES.NS')
        quantity: Number of units to buy (optional if amount is provided)
        amount: Investment amount in INR (optional, will calculate quantity based on LTP)
        order_type: Order type (default: MARKET)
        product: Product type (default: CNC for delivery)
    
    Returns:
        Order placement result
    """
    if not quantity and not amount:
        return {"error": "Either quantity or amount must be provided"}
    
    return await place_kite_order(
        symbol=symbol,
        quantity=quantity or 0,
        amount=amount,
        order_type=order_type,
        product=product
    )


@mcp.tool()
async def place_orders_for_opportunities(
    total_amount: float = 1000.0,
    symbols: Optional[list[str]] = None,
    min_fall_pct: float = -2.0,
    min_rsi: float = 50,
    require_st_green: bool = True,
    order_type: str = "MARKET",
    product: str = "CNC"
) -> dict[str, Any]:
    """
    Automatically place orders for all buy opportunities found.
    
    Distributes the total investment amount equally across all opportunities.
    
    Args:
        total_amount: Total investment amount in INR to distribute across opportunities (default: 1000, minimum: 1000)
        symbols: List of ETF symbols to analyze (optional, uses default watchlist if not provided)
        min_fall_pct: Minimum fall percentage (default: -2.0)
        min_rsi: Minimum RSI value (default: 50)
        require_st_green: Require Supertrend to be green (default: true)
        order_type: Order type (default: MARKET)
        product: Product type (default: CNC)
    
    Returns:
        Dictionary with order placement results for all opportunities
    """
    # Require approval for amounts >= 2500
    if total_amount >= 2500:
        logger.info(f"Amount {total_amount} Rs requires user approval (>= 2500 Rs threshold)")
        return {
            "status": "approval_required",
            "message": f"⚠️ Investment amount of ₹{total_amount:,.2f} requires approval",
            "details": {
                "total_amount": total_amount,
                "threshold": 2500,
                "reason": "Amount is ₹2,500 or above",
                "action_required": "Please confirm you want to proceed with this investment amount"
            },
            "approval_prompt": f"Do you want to proceed with placing orders totaling ₹{total_amount:,.2f}? This will be distributed across all buy opportunities found."
        }
    
    if symbols is None:
        symbols = DEFAULT_WATCHLIST
    
    logger.info(
        f"Placing orders for opportunities | total_amount={total_amount} | symbols={symbols} | "
        f"min_fall_pct={min_fall_pct} | min_rsi={min_rsi} | require_st_green={require_st_green} | "
        f"order_type={order_type} | product={product}"
    )
    
    # Find buy opportunities
    candidates = []
    for symbol in symbols:
        result = fetch_etf_data(symbol)
        if "error" in result:
            continue
        
        meets_criteria = (
            result.get("price_above_ema20", False) and
            result.get("price_above_ema50", False) and
            result["rsi"] > min_rsi and
            (not require_st_green or result["is_st_green"]) and
            result["fall_pct"] <= min_fall_pct
        )
        
        if meets_criteria:
            candidates.append(result)
    
    if not candidates:
        logger.info("No buy opportunities found for order placement")
        return {
            "status": "no_opportunities",
            "message": "No buy opportunities found matching the criteria"
        }
    
    # Distribute amount equally across opportunities
    amount_per_etf = total_amount / len(candidates)
    logger.info(
        f"Distributing total amount across opportunities | count={len(candidates)} | amount_per_etf={round(amount_per_etf, 2)}"
    )
    
    # Place orders for each opportunity
    order_results = []
    for candidate in candidates:
        order_result = await place_kite_order(
            symbol=candidate["symbol"],
            quantity=0,
            amount=amount_per_etf,
            order_type=order_type,
            product=product
        )
        order_results.append({
            "etf_analysis": candidate,
            "order_result": order_result
        })
    
    logger.info(f"Completed batch order placement | orders_attempted={len(order_results)}")
    return {
        "status": "success",
        "total_amount": total_amount,
        "amount_per_etf": round(amount_per_etf, 2),
        "opportunities_count": len(candidates),
        "orders": order_results
    }


@mcp.tool()
async def confirm_and_place_orders(
    total_amount: float,
    symbols: Optional[list[str]] = None,
    min_fall_pct: float = -2.0,
    min_rsi: float = 50,
    require_st_green: bool = True,
    order_type: str = "MARKET",
    product: str = "CNC"
) -> dict[str, Any]:
    """
    Confirm and place orders after approval. Use this after receiving approval_required status.
    
    This tool bypasses the approval check and proceeds directly with order placement.
    Only use this after the user has explicitly approved the investment amount.
    
    Args:
        total_amount: Total investment amount in INR (must be >= 1000)
        symbols: List of ETF symbols to analyze (optional, uses default watchlist if not provided)
        min_fall_pct: Minimum fall percentage (default: -2.0)
        min_rsi: Minimum RSI value (default: 50)
        require_st_green: Require Supertrend to be green (default: true)
        order_type: Order type (default: MARKET)
        product: Product type (default: CNC)
    
    Returns:
        Dictionary with order placement results for all opportunities
    """
    if symbols is None:
        symbols = DEFAULT_WATCHLIST
    
    logger.info(
        f"[CONFIRMED] Placing orders for opportunities | total_amount={total_amount} | symbols={symbols} | "
        f"min_fall_pct={min_fall_pct} | min_rsi={min_rsi} | require_st_green={require_st_green} | "
        f"order_type={order_type} | product={product}"
    )
    
    # Find buy opportunities
    candidates = []
    for symbol in symbols:
        result = fetch_etf_data(symbol)
        if "error" in result:
            continue
        
        meets_criteria = (
            result.get("price_above_ema20", False) and
            result.get("price_above_ema50", False) and
            result["rsi"] > min_rsi and
            (not require_st_green or result["is_st_green"]) and
            result["fall_pct"] <= min_fall_pct
        )
        
        if meets_criteria:
            candidates.append(result)
    
    if not candidates:
        logger.info("No buy opportunities found for order placement")
        return {
            "status": "no_opportunities",
            "message": "No buy opportunities found matching the criteria"
        }
    
    # Distribute amount equally across opportunities
    amount_per_etf = total_amount / len(candidates)
    logger.info(
        f"Distributing total amount across opportunities | count={len(candidates)} | amount_per_etf={round(amount_per_etf, 2)}"
    )
    
    # Place orders for each opportunity
    order_results = []
    for candidate in candidates:
        order_result = await place_kite_order(
            symbol=candidate["symbol"],
            quantity=0,
            amount=amount_per_etf,
            order_type=order_type,
            product=product
        )
        order_results.append({
            "etf_analysis": candidate,
            "order_result": order_result
        })
    
    logger.info(f"Completed batch order placement | orders_attempted={len(order_results)}")
    return {
        "status": "success",
        "total_amount": total_amount,
        "amount_per_etf": round(amount_per_etf, 2),
        "opportunities_count": len(candidates),
        "orders": order_results
    }

@mcp.tool()
async def get_kite_holdings() -> dict[str, Any]:
    """
    Fetch current holdings from Kite Zerodha account.
    
    Returns:
        Dictionary with holdings information including quantity, average price, LTP, and P&L
    """
    session = await get_kite_session()
    if not session:
        return {"error": "Failed to connect to Kite MCP server"}
    
    try:
        logger.info("Fetching holdings from Kite")
        
        # Call Kite MCP to get holdings
        result = await session.call_tool("get_holdings", arguments={})
        
        logger.info("Holdings fetched successfully")
        return {
            "status": "success",
            "holdings": result
        }
    except Exception as e:
        logger.error(f"Error fetching holdings: {e}")
        return {"error": str(e)}



if __name__ == "__main__":
    logger.info("Starting ETF Analysis FastMCP server")
    logger.info(f"Default watchlist loaded with {len(DEFAULT_WATCHLIST)} symbols: {DEFAULT_WATCHLIST}")
    mcp.run()


