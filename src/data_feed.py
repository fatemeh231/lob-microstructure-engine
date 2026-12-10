# src/data_feed.py
import ccxt.async_support as ccxt
import pandas as pd
import asyncio
from datetime import datetime
import logging
import sys

# 🧠 SMART FIX: Only apply nest_asyncio in local Spyder/Jupyter environments.
# This prevents it from breaking asyncio.run() in Streamlit Cloud.
if 'ipykernel' in sys.modules or 'spyder' in sys.modules:
    try:
        import nest_asyncio
        nest_asyncio.apply()
    except ImportError:
        pass

# Configure clean logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# The "Golden 5" - Most reliable APIs, highest liquidity
EXCHANGE_IDS = ['binance', 'okx', 'bybit', 'bitget', 'mexc']

async def fetch_single_exchange_lob(exchange_id: str, symbol: str, limit: int) -> pd.DataFrame:
    exchange = None
    try:
        exchange_class = getattr(ccxt, exchange_id)
        
        # Force the correct USDT-Margined endpoint per exchange
        market_type = 'future' if exchange_id == 'binance' else 'swap'
            
        exchange = exchange_class({
            'enableRateLimit': False,
            'options': {'defaultType': market_type}, 
            'timeout': 10000
        })
        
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
    
    tasks = [asyncio.create_task(fetch_single_exchange_lob(ex_id, symbol, limit)) 
             for ex_id in EXCHANGE_IDS]
    
    results = await asyncio.gather(*tasks, return_exceptions=True)
    
    valid_results = [r for r in results if isinstance(r, pd.DataFrame) and not r.empty]
    
    if not valid_results:
        logging.error("Failed to fetch data from ANY exchange.")
        return pd.DataFrame()
    
    global_lob = pd.concat(valid_results, ignore_index=True)
    global_lob = global_lob.sort_values(by=['exchange', 'side', 'price'], ascending=[True, True, False])
    
    elapsed = (datetime.utcnow() - start_time).total_seconds()
    successful_exchanges = global_lob['exchange'].unique()
    
    logging.info(f"✅ Global LOB fetched in {elapsed:.2f}s from {len(successful_exchanges)}/{len(EXCHANGE_IDS)} exchanges.")
    logging.info(f"📊 Active sources: {', '.join(successful_exchanges)}")
    
    return global_lob
