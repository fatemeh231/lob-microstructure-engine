# app/pages/1_live_depth_chart.py
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import asyncio
import sys
import os

# Ensure src is in path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'src')))

from data_feed import fetch_global_order_book, EXCHANGE_IDS
from metrics import calculate_basic_metrics, calculate_obi_at_depth, calculate_exchange_level_obi

st.set_page_config(layout="wide", page_title="LOB Microstructure Engine")
st.title("📊 Live Depth Chart & Microstructure Metrics")

# --- Sidebar Controls ---
st.sidebar.header("⚙️ Configuration")
symbol = st.sidebar.selectbox("Trading Pair", ["BTC/USDT:USDT", "ETH/USDT:USDT"], index=0)

# Snap slider to valid Binance depths to prevent API errors
raw_limit = st.sidebar.slider("Order Book Depth Levels", 10, 100, 20)
valid_limits = [5, 10, 20, 50, 100, 500, 1000]
limit = min(valid_limits, key=lambda x: abs(x - raw_limit))

exchange_filter = st.sidebar.multiselect(
    "Select Exchanges to Aggregate",
    EXCHANGE_IDS,
    default=['binance', 'okx', 'bybit', 'bitget']
)

# --- Data Fetching with Robust Caching ---
@st.cache_data(ttl=10) # 10-second cache prevents API spam
def get_lob_data(sym, ex_list, lim):
    import data_feed
    
    # Temporarily override the global EXCHANGE_IDS in data_feed for the filter
    original_ids = data_feed.EXCHANGE_IDS
    data_feed.EXCHANGE_IDS = ex_list
    
    try:
        # asyncio.run is perfectly safe here in Streamlit's isolated cache thread
        df = asyncio.run(data_feed.fetch_global_order_book(symbol=sym, limit=lim))
    except Exception as e:
        st.error(f"Data fetch error: {e}")
        df = pd.DataFrame()
    finally:
        # Restore original IDs
        data_feed.EXCHANGE_IDS = original_ids
        
    return df

# --- UI Execution ---
with st.spinner("🔄 Fetching live liquidity data from exchanges..."):
    df = get_lob_data(symbol, exchange_filter, limit)

if df is not None and not df.empty:
    st.success(f"✅ Successfully fetched data from {len(df['exchange'].unique())} exchanges.")
    
    # --- Calculate Metrics ---
    metrics = calculate_basic_metrics(df)
    obi_depth = calculate_obi_at_depth(df, depth_levels=[5, 10, 20])
    ex_obi = calculate_exchange_level_obi(df, depth=10)
    
    # --- Top Metrics Row ---
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Weighted Mid-Price", f"${metrics.get('weighted_mid', 0):,.2f}")
    
    spread = metrics.get('effective_spread', 0)
    col2.metric("Effective Spread", f"${spread:,.2f}", 
                delta="Arb Opportunity!" if spread < 0 else "Normal")
    
    obi_10 = obi_depth.get('obi_top_10', 0)
    col3.metric("Global OBI (Top 10)", f"{obi_10:+.4f}", 
                delta="Bullish" if obi_10 > 0.1 else "Bearish" if obi_10 < -0.1 else "Neutral")
    col4.metric("Total Bid Vol (Top 10)", f"{obi_depth.get('bid_vol_top_10', 0):,.2f}")

    st.markdown("---")
    
    # --- Plotly Depth Chart ---
    st.subheader("📉 Aggregated Order Book Depth")
    
    bids = df[df['side'] == 'bid'].sort_values('price', ascending=False)
    asks = df[df['side'] == 'ask'].sort_values('price', ascending=True)
    
    bids['cumulative_volume'] = bids['volume'].cumsum()
    asks['cumulative_volume'] = asks['volume'].cumsum()
    
    fig = go.Figure()
    
    fig.add_trace(go.Scatter(
        x=bids['price'], y=bids['cumulative_volume'], mode='lines', name='Bids (Buy Walls)', 
        line=dict(color='rgba(0, 255, 0, 0.8)', width=2),
        fill='tozeroy', fillcolor='rgba(0, 255, 0, 0.1)'
    ))
    
    fig.add_trace(go.Scatter(
        x=asks['price'], y=asks['cumulative_volume'], mode='lines', name='Asks (Sell Walls)', 
        line=dict(color='rgba(255, 0, 0, 0.8)', width=2),
        fill='tozeroy', fillcolor='rgba(255, 0, 0, 0.1)'
    ))
    
    fig.update_layout(
        title=f"Cumulative Depth Chart: {symbol}",
        xaxis_title="Price (USDT)",
        yaxis_title="Cumulative Volume",
        template="plotly_dark",
        hovermode="x unified",
        height=600
    )
    
    st.plotly_chart(fig, use_container_width=True)
    
    # --- Exchange OBI Table ---
    st.subheader("🏢 Exchange-Level OBI (Top 10 levels)")
    # Using st.dataframe safely. If background_gradient still causes issues, we can remove the styling.
    st.dataframe(ex_obi.style.background_gradient(cmap='RdYlGn', subset=['obi']), use_container_width=True)

else:
    st.error("❌ Failed to fetch data. The exchanges may be temporarily throttling the connection. Wait 10 seconds and the cache will retry.")