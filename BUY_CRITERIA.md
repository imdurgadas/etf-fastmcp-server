# Buy Recommendation Criteria

## Default Watchlist

The system uses a predefined watchlist for buy opportunity evaluation:
- **INFRABEES.NS** - Infrastructure ETF
- **PSUBNKBEES.NS** - PSU Bank ETF
- **NIFTYBEES.NS** - Nifty 50 ETF
- **GOLDBEES.NS** - Gold ETF
- **SILVER1.NS** - Silver ETF
- **CPSEETF.NS** - CPSE ETF
- **ITBEES.NS** - IT ETF

When calling `find_buy_opportunities` without specifying symbols, it automatically evaluates these ETFs.

## Buy Logic

The `find_buy_opportunities` tool implements the following criteria for buy recommendations:

### Required Conditions (ALL must be met):

1. **Price Above EMA 20**: Current price (LTP) must be above the 20-period Exponential Moving Average
2. **Price Above EMA 50**: Current price (LTP) must be above the 50-period Exponential Moving Average
3. **RSI > 50**: Relative Strength Index must be greater than 50 (default threshold)
4. **Super Trend Green**: Super Trend indicator must be in bullish (green) state
5. **Fall Percentage**: Minimum 2% or more price decline required (default: -2.0%)

## Technical Indicators

### EMA (Exponential Moving Average)
- **EMA 20**: 20-period exponential moving average
- **EMA 50**: 50-period exponential moving average
- **Purpose**: Identifies trend direction; price above both EMAs indicates bullish momentum

### RSI (Relative Strength Index)
- **Period**: 14
- **Purpose**: Measures momentum and overbought/oversold conditions
- **Threshold**: > 50 indicates positive momentum

### Super Trend
- **Length**: 10
- **Multiplier**: 3
- **Purpose**: Trend-following indicator
- **Signal**: Green (1) indicates bullish trend

## Response Format

Each ETF analysis includes:
```json
{
  "symbol": "NIFTYBEES.NS",
  "ltp": 245.50,
  "prev_close": 247.00,
  "fall_pct": -0.61,
  "rsi": 55.23,
  "ema_20": 243.15,
  "ema_50": 240.80,
  "price_above_ema20": true,
  "price_above_ema50": true,
  "is_st_green": true,
  "status": "success"
}
```

## Usage Examples

### Using Default Watchlist
```python
# Automatically evaluates all watchlist ETFs
find_buy_opportunities()
```

### Using Custom Symbols
```python
# Evaluate specific ETFs
find_buy_opportunities(
    symbols=["NIFTYBEES.NS", "GOLDBEES.NS"],
    min_fall_pct=-2.0,  # Minimum 2% decline required
    min_rsi=50,         # RSI threshold
    require_st_green=True  # Require green Super Trend
)
```

### Adjusting Criteria
```python
# More aggressive criteria
find_buy_opportunities(
    min_fall_pct=-3.0,  # Require 3% decline
    min_rsi=55,         # Higher RSI threshold
    require_st_green=True
)
```

### Relaxed Criteria
```python
# More lenient criteria
find_buy_opportunities(
    min_fall_pct=-1.0,  # Only 1% decline needed
    min_rsi=45,         # Lower RSI threshold
    require_st_green=False  # Don't require green Super Trend
)
```

## Buy Signal Logic

An ETF qualifies as a buy opportunity when:
```
price_above_ema20 AND
price_above_ema50 AND
rsi > min_rsi AND
(is_st_green OR NOT require_st_green) AND
fall_pct <= min_fall_pct
```

This ensures the ETF is:
- In an uptrend (above both EMAs)
- Has positive momentum (RSI > threshold)
- Confirmed by Super Trend indicator (optional)
- Available at a discount (fall % check)

## Ranking

Buy opportunities are ranked by fall percentage (deepest fall first), providing the best entry points among qualifying ETFs.

## Integration with Order Placement

Once opportunities are identified, you can:

1. **Manual Review**: Review each opportunity and place individual orders
   ```python
   place_order_for_etf(symbol="NIFTYBEES.NS", amount=10000)
   ```

2. **Automatic Placement**: Place orders for all opportunities at once
   ```python
   place_orders_for_opportunities(total_amount=50000)
   ```

The automatic placement distributes the total investment equally across all qualifying ETFs.