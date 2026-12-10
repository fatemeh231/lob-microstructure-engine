# src/metrics.py
import pandas as pd
import numpy as np
from typing import Dict, List
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def calculate_basic_metrics(global_lob: pd.DataFrame) -> Dict:
    """
    Calculates Best Bid, Best Ask, Effective Spread, and Weighted Mid-Price
    from the aggregated global order book.
    """
    # Separate bids and asks
    bids = global_lob[global_lob['side'] == 'bid'].copy()
    asks = global_lob[global_lob['side'] == 'ask'].copy()
    
    if bids.empty or asks.empty:
        logging.warning("Empty bids or asks. Cannot calculate metrics.")
        return {}
    
    # Get best bid (highest price) and best ask (lowest price)
    best_bid_row = bids.loc[bids['price'].idxmax()]
    best_ask_row = asks.loc[asks['price'].idxmin()]
    
    best_bid = best_bid_row['price']
    best_ask = best_ask_row['price']
    
    # Effective Spread
    effective_spread = best_ask - best_bid
    
    # Simple Mid-Price
    simple_mid = (best_bid + best_ask) / 2
    
    # Weighted Mid-Price (accounts for liquidity depth at the top of the book)
    # Formula: (Best_Ask * Best_Bid_Vol + Best_Bid * Best_Ask_Vol) / (Best_Bid_Vol + Best_Ask_Vol)
    best_bid_vol = best_bid_row['volume']
    best_ask_vol = best_ask_row['volume']
    
    if (best_bid_vol + best_ask_vol) > 0:
        weighted_mid = (best_ask * best_bid_vol + best_bid * best_ask_vol) / (best_bid_vol + best_ask_vol)
    else:
        weighted_mid = simple_mid
    
    return {
        'best_bid': best_bid,
        'best_ask': best_ask,
        'effective_spread': effective_spread,
        'simple_mid': simple_mid,
        'weighted_mid': weighted_mid,
        'best_bid_vol': best_bid_vol,
        'best_ask_vol': best_ask_vol
    }

def calculate_obi_at_depth(global_lob: pd.DataFrame, depth_levels: List[int] = [5, 10, 20]) -> Dict:
    """
    Calculates Order Book Imbalance (OBI) at different depth levels.
    OBI = (Bid_Vol - Ask_Vol) / (Bid_Vol + Ask_Vol)
    Ranges from -1 (pure selling) to +1 (pure buying).
    """
    bids = global_lob[global_lob['side'] == 'bid'].copy()
    asks = global_lob[global_lob['side'] == 'ask'].copy()
    
    if bids.empty or asks.empty:
        return {}
    
    # Sort bids descending (highest first), asks ascending (lowest first)
    bids = bids.sort_values('price', ascending=False)
    asks = asks.sort_values('price', ascending=True)
    
    obi_results = {}
    
    for depth in depth_levels:
        # Get top N levels
        top_bids = bids.head(depth)
        top_asks = asks.head(depth)
        
        # Sum volumes
        bid_vol = top_bids['volume'].sum()
        ask_vol = top_asks['volume'].sum()
        
        # Calculate OBI
        total_vol = bid_vol + ask_vol
        if total_vol > 0:
            obi = (bid_vol - ask_vol) / total_vol
        else:
            obi = 0.0
        
        obi_results[f'obi_top_{depth}'] = obi
        obi_results[f'bid_vol_top_{depth}'] = bid_vol
        obi_results[f'ask_vol_top_{depth}'] = ask_vol
    
    return obi_results

def calculate_exchange_level_obi(global_lob: pd.DataFrame, depth: int = 10) -> pd.DataFrame:
    """
    Calculates OBI for each exchange individually to detect cross-exchange pressure.
    This is crucial for your Toobit analyst role to compare liquidity health.
    """
    results = []
    
    for exchange in global_lob['exchange'].unique():
        ex_lob = global_lob[global_lob['exchange'] == exchange]
        
        bids = ex_lob[ex_lob['side'] == 'bid'].sort_values('price', ascending=False).head(depth)
        asks = ex_lob[ex_lob['side'] == 'ask'].sort_values('price', ascending=True).head(depth)
        
        bid_vol = bids['volume'].sum()
        ask_vol = asks['volume'].sum()
        
        total_vol = bid_vol + ask_vol
        if total_vol > 0:
            obi = (bid_vol - ask_vol) / total_vol
        else:
            obi = 0.0
        
        results.append({
            'exchange': exchange,
            'bid_vol': bid_vol,
            'ask_vol': ask_vol,
            'obi': obi
        })
    
    # Sort by OBI descending to see which exchange has the most buying pressure
    return pd.DataFrame(results).sort_values('obi', ascending=False)

def generate_microstructure_report(global_lob: pd.DataFrame) -> Dict:
    """
    Generates a comprehensive microstructure report combining all metrics.
    """
    report = {}
    
    # 1. Basic metrics
    basic = calculate_basic_metrics(global_lob)
    report.update(basic)
    
    # 2. OBI at different depths
    obi_depth = calculate_obi_at_depth(global_lob, depth_levels=[5, 10, 20])
    report.update(obi_depth)
    
    # 3. Exchange-level OBI
    exchange_obi = calculate_exchange_level_obi(global_lob, depth=10)
    report['exchange_obi'] = exchange_obi
    
    # 4. Global sentiment (average of top 10 OBI across all exchanges)
    if not exchange_obi.empty:
        report['global_obi_sentiment'] = exchange_obi['obi'].mean()
    
    return report

# --- TESTING BLOCK ---
if __name__ == "__main__":
    import sys
    import os
    sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
    
    from src.data_feed import fetch_global_order_book
    import asyncio
    
    print("🚀 Fetching data and calculating microstructure metrics...\n")
    
    # Fetch fresh data
    df = asyncio.run(fetch_global_order_book(symbol='BTC/USDT:USDT', limit=20))
    
    if not df.empty:
        # Generate report
        report = generate_microstructure_report(df)
        
        print("="*70)
        print("📊 MICROSTRUCTURE REPORT")
        print("="*70)
        
        print(f"\n💰 Best Bid: ${report['best_bid']:,.2f}")
        print(f"💰 Best Ask: ${report['best_ask']:,.2f}")
        print(f"📏 Effective Spread: ${report['effective_spread']:,.2f}")
        print(f"⚖️  Simple Mid-Price: ${report['simple_mid']:,.2f}")
        print(f"⚖️  Weighted Mid-Price: ${report['weighted_mid']:,.2f}")
        
        print(f"\n📊 Order Book Imbalance (OBI):")
        print(f"   Top 5 levels:  {report['obi_top_5']:+.4f} (Bid Vol: {report['bid_vol_top_5']:,.2f}, Ask Vol: {report['ask_vol_top_5']:,.2f})")
        print(f"   Top 10 levels: {report['obi_top_10']:+.4f} (Bid Vol: {report['bid_vol_top_10']:,.2f}, Ask Vol: {report['ask_vol_top_10']:,.2f})")
        print(f"   Top 20 levels: {report['obi_top_20']:+.4f} (Bid Vol: {report['bid_vol_top_20']:,.2f}, Ask Vol: {report['ask_vol_top_20']:,.2f})")
        
        print(f"\n🌍 Global OBI Sentiment: {report['global_obi_sentiment']:+.4f}")
        if report['global_obi_sentiment'] > 0.1:
            print("   → Strong BUYING pressure across exchanges")
        elif report['global_obi_sentiment'] < -0.1:
            print("   → Strong SELLING pressure across exchanges")
        else:
            print("   → Balanced market, no clear directional bias")
        
        print(f"\n🏢 Exchange-Level OBI (Top 10 levels) - *Analyst View*:")
        print(report['exchange_obi'].to_string(index=False))
        print("\n" + "="*70)
    else:
        print("❌ Failed to fetch data.")