# -*- coding: utf-8 -*-
"""
Created on Thu Dec 10 12:58:25 2026

@author: seyedeh fatemeh hosseininasab
"""

# src/test_exchanges.py
import ccxt.async_support as ccxt
import pandas as pd
import asyncio
import time
import nest_asyncio

# Patch asyncio for Spyder/Jupyter
nest_asyncio.apply()

# Comprehensive list of top & mid-tier exchanges to test
EXCHANGES_TO_TEST = [
    # The Giants (Should work)
    'binance', 'okx', 'bybit', 'bitget', 'mexc', 'gate', 'kucoin',
    
    # Rising Stars & High Volume (Let's see which work)
    'bingx', 'toobit', 'htx', 'coinex', 'phemex', 'whitebit', 
    'bitmart', 'lbank', 'xt', 'coinw', 'bitunix', 'blofin'
]

async def test_single_exchange(exchange_id: str) -> dict:
    exchange = None
    start_time = time.time()
    
    try:
        # Check if exchange exists in this CCXT version
        if not hasattr(ccxt, exchange_id):
            return {
                'exchange': exchange_id,
                'status': '❌ FAILED',
                'reason': 'Not found in CCXT',
                'time_s': round(time.time() - start_time, 2)
            }
        
        exchange_class = getattr(ccxt, exchange_id)
        
        # Binance uses 'future' for USDT-M, most others use 'swap'
        market_type = 'future' if exchange_id == 'binance' else 'swap'
        
        exchange = exchange_class({
            'enableRateLimit': False,
            'options': {'defaultType': market_type},
            'timeout': 5000
        })
        
        # Try to fetch a tiny order book (limit=5 is enough to prove it works)
        symbol = 'BTC/USDT:USDT' if exchange_id != 'binance' else 'BTC/USDT'
        ob = await exchange.fetch_order_book(symbol, limit=5)
        
        return {
            'exchange': exchange_id,
            'status': '✅ SUCCESS',
            'reason': f"Fetched {len(ob['bids'])} bids, {len(ob['asks'])} asks",
            'time_s': round(time.time() - start_time, 2)
        }
        
    except ccxt.NotSupported:
        return {
            'exchange': exchange_id,
            'status': '❌ FAILED',
            'reason': 'Perpetuals not supported',
            'time_s': round(time.time() - start_time, 2)
        }
    except ccxt.BadSymbol:
        return {
            'exchange': exchange_id,
            'status': '❌ FAILED',
            'reason': 'Symbol BTC/USDT not found',
            'time_s': round(time.time() - start_time, 2)
        }
    except ccxt.NetworkError as e:
        return {
            'exchange': exchange_id,
            'status': '❌ FAILED',
            'reason': f'Network error: {str(e)[:40]}',
            'time_s': round(time.time() - start_time, 2)
        }
    except Exception as e:
        return {
            'exchange': exchange_id,
            'status': '❌ FAILED',
            'reason': f'Unexpected: {str(e)[:40]}',
            'time_s': round(time.time() - start_time, 2)
        }
    finally:
        if exchange is not None:
            try:
                await exchange.close()
            except Exception:
                pass

async def run_compatibility_test():
    print("🚀 Starting Comprehensive Exchange Compatibility Test...\n")
    print(f"Testing {len(EXCHANGES_TO_TEST)} exchanges for USDT-Margined Perpetuals...\n")
    
    # Run all tests concurrently
    tasks = [test_single_exchange(ex_id) for ex_id in EXCHANGES_TO_TEST]
    results = await asyncio.gather(*tasks)
    
    # Convert to DataFrame for clean display
    df = pd.DataFrame(results)
    
    # Sort by status (SUCCESS first) then by time
    df = df.sort_values(by=['status', 'time_s'], ascending=[False, True])
    
    print("="*80)
    print("📊 EXCHANGE COMPATIBILITY REPORT")
    print("="*80)
    
    # Display the full table
    pd.set_option('display.max_colwidth', None)
    print(df.to_string(index=False))
    print("="*80)
    
    # Summary
    success_count = len(df[df['status'] == '✅ SUCCESS'])
    print(f"\n🏆 SUMMARY: {success_count}/{len(EXCHANGES_TO_TEST)} exchanges are fully compatible!")
    print("💡 Next Step: We will update data_feed.py to use ONLY the '✅ SUCCESS' exchanges.")

if __name__ == "__main__":
    asyncio.run(run_compatibility_test())