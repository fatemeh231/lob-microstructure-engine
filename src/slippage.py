# -*- coding: utf-8 -*-
"""
Created on Thu Dec 10 11:56:22 2026

@author: seyeeh fatemeh hosseininasab
"""

# src/slippage.py
import pandas as pd
import numpy as np
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def simulate_market_order(global_lob: pd.DataFrame, exchange: str, side: str, target_usd_amount: float) -> dict:
    """
    Simulates a market order walking the order book to calculate exact execution price and slippage.
    
    :param global_lob: The aggregated DataFrame from data_feed.py
    :param exchange: The specific exchange to simulate on (e.g., 'bybit', 'toobit')
    :param side: 'buy' (walks the asks) or 'sell' (walks the bids)
    :param target_usd_amount: The size of the order in USD (e.g., 50000 for $50k)
    :return: Dictionary with execution metrics
    """
    # Filter for the specific exchange and side
    ex_lob = global_lob[global_lob['exchange'] == exchange].copy()
    
    if ex_lob.empty:
        return {"error": f"No data available for {exchange}"}
    
    if side == 'buy':
        # For a market buy, we consume the ASK book (lowest price first)
        book = ex_lob[ex_lob['side'] == 'ask'].sort_values('price', ascending=True)
        reference_price = ex_lob[ex_lob['side'] == 'bid']['price'].max() # Best bid as fair value
    else:
        # For a market sell, we consume the BID book (highest price first)
        book = ex_lob[ex_lob['side'] == 'bid'].sort_values('price', ascending=False)
        reference_price = ex_lob[ex_lob['side'] == 'ask']['price'].min() # Best ask as fair value

    if book.empty:
        return {"error": f"No {'ask' if side == 'buy' else 'bid'} liquidity on {exchange}"}

    # Simulation variables
    remaining_usd = target_usd_amount
    total_btc_filled = 0.0
    total_cost_usd = 0.0
    levels_consumed = 0
    execution_details = []

    # Walk the book
    for index, row in book.iterrows():
        price = row['price']
        volume = row['volume']
        
        # Value of this entire level
        level_value_usd = price * volume
        
        if remaining_usd >= level_value_usd:
            # We consume the entire level
            total_btc_filled += volume
            total_cost_usd += level_value_usd
            remaining_usd -= level_value_usd
            levels_consumed += 1
            execution_details.append(f"Level {levels_consumed}: Filled {volume:.4f} BTC @ ${price:.2f}")
        else:
            # We partially fill this level and the order is complete
            partial_btc = remaining_usd / price
            total_btc_filled += partial_btc
            total_cost_usd += remaining_usd
            levels_consumed += 1
            execution_details.append(f"Level {levels_consumed}: Partially filled {partial_btc:.4f} BTC @ ${price:.2f}")
            break

    # Calculate Metrics
    if total_btc_filled > 0:
        avg_execution_price = total_cost_usd / total_btc_filled
        slippage_usd = total_cost_usd - (total_btc_filled * reference_price) if side == 'buy' else (total_btc_filled * reference_price) - total_cost_usd
        slippage_bps = (slippage_usd / target_usd_amount) * 10000 # Basis points
        
        return {
            "exchange": exchange,
            "side": side.upper(),
            "target_usd": target_usd_amount,
            "reference_price": reference_price,
            "avg_execution_price": avg_execution_price,
            "total_btc_filled": total_btc_filled,
            "levels_consumed": levels_consumed,
            "slippage_usd": slippage_usd,
            "slippage_bps": slippage_bps,
            "fill_percentage": 100.0 if remaining_usd < 1.0 else ((target_usd_amount - remaining_usd) / target_usd_amount) * 100,
            "execution_details": execution_details
        }
    else:
        return {"error": "Insufficient liquidity to fill any portion of the order."}

# --- TESTING BLOCK ---
if __name__ == "__main__":
    import sys
    sys.path.append('..')
    from data_feed import fetch_global_order_book
    import asyncio

    print("🚀 Fetching data and simulating market orders...\n")
    
    # Fetch fresh data
    df = asyncio.run(fetch_global_order_book(symbol='BTC/USDT:USDT', limit=20, market_type='swap'))
    
    if not df.empty:
        print("="*60)
        print("📉 SLIPPAGE SIMULATION REPORT")
        print("="*60)
        
        # Simulate a $50,000 Market BUY on Bybit
        print("\n🛒 Simulating $50,000 MARKET BUY on BYBIT:")
        sim_buy = simulate_market_order(df, exchange='bybit', side='buy', target_usd_amount=50000)
        
        if "error" not in sim_buy:
            print(f"   Reference Price (Best Bid): ${sim_buy['reference_price']:.2f}")
            print(f"   Avg Execution Price:        ${sim_buy['avg_execution_price']:.2f}")
            print(f"   Total BTC Filled:           {sim_buy['total_btc_filled']:.4f} BTC")
            print(f"   Levels Consumed:            {sim_buy['levels_consumed']}")
            print(f"   Slippage Cost:              ${sim_buy['slippage_usd']:.2f} ({sim_buy['slippage_bps']:.1f} bps)")
            print(f"   Fill Percentage:            {sim_buy['fill_percentage']:.1f}%")
        else:
            print(f"   Error: {sim_buy['error']}")

        print("-" * 60)
        
        # Simulate a $50,000 Market BUY on Toobit (Your exchange!)
        print("\n🛒 Simulating $50,000 MARKET BUY on TOOBIT:")
        sim_toobit = simulate_market_order(df, exchange='toobit', side='buy', target_usd_amount=50000)
        
        if "error" not in sim_toobit:
            print(f"   Reference Price (Best Bid): ${sim_toobit['reference_price']:.2f}")
            print(f"   Avg Execution Price:        ${sim_toobit['avg_execution_price']:.2f}")
            print(f"   Total BTC Filled:           {sim_toobit['total_btc_filled']:.4f} BTC")
            print(f"   Levels Consumed:            {sim_toobit['levels_consumed']}")
            print(f"   Slippage Cost:              ${sim_toobit['slippage_usd']:.2f} ({sim_toobit['slippage_bps']:.1f} bps)")
        else:
            print(f"   Error: {sim_toobit['error']}")
            
        print("\n" + "="*60)
    else:
        print("❌ Failed to fetch data for simulation.")