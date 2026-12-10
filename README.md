# 🌍 Global Limit Order Book (LOB) & Microstructure Engine

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![CCXT](https://img.shields.io/badge/CCXT-4.3.50-green.svg)](https://github.com/ccxt/ccxt)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.32.0-red.svg)](https://streamlit.io)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

> **A real-time, multi-exchange perpetual futures liquidity radar that reveals hidden order book walls, calculates Order Book Imbalance (OBI), and simulates slippage — built by a Toobit analyst.**

![Dashboard Preview](docs/dashboard_preview.png)[https://lob-microstructure-engine-bt3akdvx86uoqe62xg8thp.streamlit.app/live_depth_chart]

---

## 🎯 The Problem

Candlestick charts only show you what *already happened*. They do not show you the hidden "walls" of buyers and sellers waiting to eat your order. This is why retail traders get **stop-hunted** or caught in **fakeouts**.

## 💡 The Solution

This engine aggregates live order book data from **8 top-tier perpetual futures exchanges** (Binance, OKX, Bybit, Bitget, MEXC, BingX, Blofin, Phemex) into a single "Global Order Book" and calculates institutional-grade microstructure metrics in real-time.

---

## ✨ Features

### 📊 Core Capabilities
- **Multi-Exchange Aggregation**: Concurrent async fetching from 8 exchanges in ~15 seconds
- **Order Book Imbalance (OBI)**: Calculated at top 5, 10, and 20 depth levels
- **Weighted Mid-Price**: A "true price" that accounts for liquidity depth (spoofing detection)
- **Effective Spread**: Real-time cross-exchange arbitrage detection
- **Exchange-Level OBI**: Compare buying/selling pressure across exchanges
- **Slippage Simulator**: Walk the book to calculate exact execution price for any order size

### 🖥️ Live Dashboard
- **Cumulative Depth Chart**: Visualize buy/sell walls with Plotly
- **Real-Time Metrics**: Live-updating OBI gauges and spread indicators
- **Exchange Comparison**: Side-by-side OBI analysis across all 8 exchanges
- **Dark Mode UI**: Professional, institutional-grade interface

---

## 🛠️ Tech Stack

| Component | Technology | Purpose |
|-----------|-----------|---------|
| **Core Language** | Python 3.11+ | Async-first architecture |
| **Data Aggregation** | `ccxt` 4.3.50 | Unified API for 8+ exchanges |
| **Async Runtime** | `asyncio` + `nest_asyncio` | Concurrent fetching |
| **Data Processing** | `pandas` 2.2.2 + `numpy` 1.26.4 | Vectorized math |
| **Visualization** | `plotly` 5.18.0 | Interactive depth charts |
| **Dashboard** | `streamlit` 1.32.0 | Live web UI |

---

## 📁 Project Structure

lob-microstructure-engine/
│
├── app/
│   ├── app.py                          # Main Streamlit router
│   └── pages/
│       └── 1_live_depth_chart.py       # Live depth chart & OBI dashboard
│
├── src/
│   ├── init.py
│   ├── data_feed.py                    # Async multi-exchange LOB fetcher
│   ├── metrics.py                      # OBI, spread, weighted mid calculations
│   ├── slippage.py                     # Market order simulation engine
│   └── test_exchanges.py               # Exchange compatibility checker
│
├── data/
│   └── raw/                            # Cached LOB snapshots (JSON)
│
├── .︎streamlit/
│   └── config.toml                     # Streamlit configuration
│
├── requirements.txt                    # Pinned dependencies
├── .⁪gitignore                          # Git ignore rules
└── README.md                           # This file


---

## 🚀 Installation

### Prerequisites
- Python 3.11+
- Miniconda/Anaconda (recommended)
- Turkish VPS or local machine with internet access

### Step 1: Clone the Repository
git clone https://github.com/fatemeh231/lob-microstructure-engine.git
cd lob-microstructure-engine

Step 2: Create Conda Environment

bash
conda create -n ds python=3.11 -y
conda activate ds

Step 3: Install Dependencies

bash
pip install -r requirements.txt

🎮 Usage
1. Test the Data Feed

bash
python src/data_feed.py

Expected output:

✅ Global LOB fetched in 15.67s from 8/8 exchanges.
📊 Active sources: binance, okx, bybit, bitget, mexc, bingx, blofin, phemex

2. Calculate Microstructure Metrics

bash
python src/metrics.py

Expected output:

📊 MICROSTRUCTURE REPORT
💰 Best Bid: $47,760.00
💰 Best Ask: $47,748.10
📏 Effective Spread: $-11.90  ← Cross-exchange arbitrage opportunity!
⚖️  Weighted Mid-Price: $47,748.10
📊 Order Book Imbalance (OBI):
   Top 10 levels: +0.9951 (Strong BUYING pressure)

3. Simulate Slippage

bash
python src/slippage.py

Expected output:

📉 SLIPPAGE SIMULATION REPORT
🛒 Simulating $50,000 MARKET BUY on BYBIT:
   Avg Execution Price: $48,290.85
   Slippage Cost: $0.46 (0.1 bps)
   Levels Consumed: 5

4. Launch the Live Dashboard

bash
streamlit run app/app.py --server.port 8501 --server.address 0.0.0.0

Open your browser to: http://localhost:8501
📊 Key Metrics Explained
Order Book Imbalance (OBI)

OBI = (Bid_Volume - Ask_Volume) / (Bid_Volume + Ask_Volume)

    Range: -1 (pure selling) to +1 (pure buying)
    OBI > +0.1: Strong buying pressure → price likely to move up
    OBI < -0.1: Strong selling pressure → price likely to move down

Weighted Mid-Price

Weighted_Mid = (Best_Ask × Best_Bid_Vol + Best_Bid × Best_Ask_Vol) / (Best_Bid_Vol + Best_Ask_Vol)

    Accounts for liquidity depth at the top of the book
    Divergence from simple mid-price signals spoofing or absorption

Effective Spread

Effective_Spread = Best_Ask - Best_Bid

    Negative spread across exchanges = live arbitrage opportunity
    Measures the true cost of immediate execution

🏢 Exchange-Level Analysis (Toobit Analyst Edge)
The engine calculates OBI per exchange,︅ enabling direct comparison:

🏢 Exchange-Level OBI (Top 10 levels):
exchange     bid_vol     ask_vol       obi
   bingx      6.5494      1.9743  +0.536  ← Strong buying
   binance    7.9360      2.4950  +0.521  ← Strong buying
     okx    806.2600    293.8000  +0.465  ← Moderate buying
   bybit      3.0820      1.5700  +0.325  ← Mild buying
  bitget      2.2710      1.8057  +0.114  ← Neutral
  phemex     18.3620     17.3490  +0.028  ← Balanced
    mexc 475227.0000 460426.0000  +0.015  ← Balanced (anchor)
  blofin   1074.0000   5001.1000  -0.646  ← Strong selling

Insight: When Toobit's OBI diverges from Binance/OKX, it signals a liquidity vacuum or cross-exchange arbitrage opportunity.︊
🧠 Architecture Highlights
1. Async-First Design

python
tasks = [asyncio.create_task(fetch_single_exchange_lob(ex_id, symbol, limit)) 
         for ex_id in EXCHANGE_IDS]
results = await asyncio.gather(*tasks, return_exceptions=True)

    All 8 exchanges fetched concurrently
    Fast exchanges don't wait for slow ones
    Graceful degradation: if one exchange fails,⁢ the others still work

2. Correct Market Type Routing

python
market_type = 'future' if exchange_id == 'binance' else 'swap'

    Binance USDT-M uses 'future' (hits fapi.binance.com)
    OKX/Bybit/Bitget use 'swap' (hits their perpetual endpoints)
    Prevents the dapi (Coin-M) endpoint block

3. Robust Error Handling

python
finally:
    if exchange is not None:
        await exchange.close()  # Prevents aiohttp memory leaks

    Guaranteed session cleanup
    No "Unclosed client session" warnings
    Stable for hours of continuous operation

🔮 Future Roadmap

    WebSocket Integration: Real-time order book updates (sub-second latency)
    Liquidation Heatmaps: Visualize liquidation clusters on the depth chart
    Funding Rate Tracker: Compare funding rates across exchanges
    Backtesting Engine: Test OBI-based strategies on historical LOB data
    Alert System: Telegram/Discord notifications for OBI spikes
    Machine Learning: Predict short-term price movements using OBI features

📈 Performance Benchmarks
Metric
	
Value
Fetch Time (8 exchanges)
	
~15-17 seconds
Data Quality
	
8/8 exchanges (100% success rate)
Top 20 Levels Volume
	
~$60B+ USD (BTC/USDT)
Memory Usage
	
<200 MB
CPU Usage
	
<15% (single core)
🤝 Contributing
This is a personal quant research project,⁪ but feedback and suggestions are welcome!‭

    Fork the repository
    Create your feature branch (git checkout -b feature/AmazingFeature)
    Commit your changes (git commit -m 'Add some AmazingFeature')
    Push to the branch (git push origin feature/AmazingFeature)
    Open a Pull Request

📬 Contact
Seyedeh Fatemeh Hosseininasab
CS Student | Toobit Analyst | Quant Trader

  📧 Email: [seyedehfatemehhosseininasab2@gmail.com]
  💼 LinkedIn: [linkedin.com/in/fatemeh-hosseininasab]
  🐙 GitHub: [github.com/fatemeh231]
  🐦 X (Twitter): [x.com/fatemeh1299]

📜 License
This project is licensed under the MIT License - see the LICENSE
 file for details.‭
🙏 Acknowledgments

  CCXT Team: For the incredible unified exchange API library
  Streamlit Team: For making data apps beautiful and easy
  Toobit: For providing the platform and inspiration for this research
  Crypto Community: For pushing the boundaries of decentralized finance
