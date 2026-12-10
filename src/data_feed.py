# -*- coding: utf-8 -*-
"""
Created on Thu Dec 10 13:38:25 2026

@author: Administrator
"""

# src/data_feed.py
import ccxt.async_support as ccxt
import pandas as pd
import asyncio
from datetime import datetime
import logging
import nest_asyncio

# 1. Patch asyncio to work flawlessly in Spyder / Jupyter
nest_asyncio.apply()

# 2. Configure clean logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# THE "PROVEN 8" - Golden 5 + 3 reliable extras
# We dropped 'xt' (suspicious volume), 'lbank', and 'whitebit' (failed the 11-exchange test)
EXCHANGE_IDS = [
    'binance', 'okx', 'bybit', 'bitget', 'mexc',  # The Golden 5
    'bingx', 'blofin', 'phemex'                   # The Proven 3
]

async def fetch_single_exchange_lob(exchange_id: str, symbol: str, limit: int) -> pd.DataFrame:
    exchange = None
    try:
        exchange_class = getattr(ccxt, exchange_id)
        
        # CRITICAL FIX: Force the correct USDT-Margined endpoint per exchange
        # Binance calls USDT-M 'future', while others call it 'swap'
        market_type = 'future' if exchange_id == 'binance' else 'swap'
            
        exchange = exchange_class({
            'enableRateLimit': True,  # RE-ENABLED to prevent VPS IP from getting Cloudflare banned
            'options': {'defaultType': market_type}, 
            'timeout': 10000
        })
        
        # Tiny stagger (0.05s) to prevent network stack choking on 8 simultaneous TCP handshakes
        await asyncio.sleep(0.05)
        
        # Fetch order book
        ob = await exchange.fetch_order_book(symbol, limit=limit)
        timestamp = datetime.utcnow().isoformat()
        
        # Safely extract price and volume
        bids = [[float(row[0]), float(row[1])] for row in ob['bids'][:limit]]
        asks = [[float(row[0]), float(row[1])] for row in ob['asks'][:limit]]
        
        bids_df = pd.DataFrame(bids, columns=['price', 'volume'])
        bids_df['side'] = 'bid'
        bids_df['exchange'] = exchange_id
        bids_df['timestamp'] = timestamp
        
        asks_df = pd.DataFrame(asks, columns=['price', 'volume'])
        asks_df['side'] = 'ask'
        asks_df['exchange'] = exchange_id
        asks_df['timestamp'] = timestamp
        
        return pd.concat([bids_df, asks_df], ignore_index=True)
        
    except ccxt.NotSupported:
        return None
    except ccxt.BadSymbol:
        return None
    except (ccxt.NetworkError, ccxt.ExchangeError) as e:
        logging.warning(f"{exchange_id}: Network/Exchange error - {str(e)[:60]}")
        return None
    except Exception as e:
        logging.warning(f"{exchange_id}: Unexpected error - {str(e)[:60]}")
        return None
    finally:
        if exchange is not None:
            try:
                await exchange.close()
            except Exception:
                pass

async def fetch_global_order_book(symbol: str = 'BTC/USDT:USDT', limit: int = 20) -> pd.DataFrame:
    logging.info(f"Fetching Global LOB for {symbol} from {len(EXCHANGE_IDS)} exchanges...")
    start_time = datetime.utcnow()
    
    # Create explicit Task objects for concurrent execution
    tasks = [asyncio.create_task(fetch_single_exchange_lob(ex_id, symbol, limit)) 
             for ex_id in EXCHANGE_IDS]
    
    # Gather all results
    results = await asyncio.gather(*tasks, return_exceptions=True)
    
    # Filter valid DataFrames
    valid_results = [r for r in results if isinstance(r, pd.DataFrame) and not r.empty]
    
    if not valid_results:
        logging.error("Failed to fetch data from ANY exchange. Check internet/proxy.")
        return pd.DataFrame()
    
    # Concatenate and sort
    global_lob = pd.concat(valid_results, ignore_index=True)
    global_lob = global_lob.sort_values(by=['exchange', 'side', 'price'], ascending=[True, True, False])
    
    elapsed = (datetime.utcnow() - start_time).total_seconds()
    successful_exchanges = global_lob['exchange'].unique()
    
    logging.info(f"✅ Global LOB fetched in {elapsed:.2f}s from {len(successful_exchanges)}/{len(EXCHANGE_IDS)} exchanges.")
    logging.info(f"📊 Active sources: {', '.join(successful_exchanges)}")
    
    return global_lob

# --- TESTING BLOCK ---
if __name__ == "__main__":
    print("🚀 Testing Unified 'Proven 8' Data Feed...\n")
    
    df_perp = asyncio.run(fetch_global_order_book(symbol='BTC/USDT:USDT', limit=20))
    
    if not df_perp.empty:
        print("\n✅ Success! Here is a snapshot of the Global PERP Order Book:")
        display_cols = ['exchange', 'side', 'price', 'volume']
        print(df_perp[display_cols].head(15).to_string(index=False))
        
        print(f"\n📈 DATA QUALITY REPORT:")
        print(f"   Total rows: {len(df_perp)}")
        print(f"   Exchanges: {len(df_perp['exchange'].unique())}")
        
        vol_summary = df_perp.groupby('exchange')['volume'].sum().sort_values(ascending=False)
        print(f"\n   🏆 Top 20 Levels Volume (in BTC):")
        for ex, vol in vol_summary.head(8).items():
            usd_equiv = vol * 47800  # Approximate BTC price for context
            print(f"      {ex:12s}: {vol:>10,.2f} BTC  (~${usd_equiv:,.0f} USD)")
    else:
        print("\n❌ Failed to fetch data.")