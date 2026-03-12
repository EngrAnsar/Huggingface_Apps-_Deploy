# ⚡ P2P Energy Exchange Simulator

![Python](https://img.shields.io/badge/Python-3.9+-blue?logo=python)
![Streamlit](https://img.shields.io/badge/Framework-Streamlit-red?logo=streamlit)
![Energy](https://img.shields.io/badge/Domain-Energy%20Markets-green)
![Status](https://img.shields.io/badge/Project-Simulation-orange)

A **real-time Peer-to-Peer (P2P) Energy Trading Simulator** that models how electricity can be traded directly between **prosumers and consumers** in a decentralized energy market.

This project demonstrates how **future smart grids and local energy markets** may operate using dynamic pricing, order books, and real-time settlement.

---

## 🚀 Features

⚡ **P2P Energy Trading Market**  
Simulates buyers and sellers trading electricity directly.

📈 **Real-Time Market Dashboard**  
Interactive interface built with Streamlit.

📊 **Order Book System**  
Displays **bids and asks** similar to financial exchanges.

🌞 **Solar Generation Model**  
Daytime solar production simulation using realistic curves.

🏭 **Multiple Market Participants**
- Industrial Buyer  
- Residential Buyer  
- Industrial Prosumer  
- Residential Prosumer  

🔌 **Grid Backup System**
If local supply is insufficient, the grid supplies power.

⚠️ **Load Shedding Simulation**
Occurs when demand exceeds grid capacity.

💰 **Market Settlement Engine**
Calculates:
- energy bought/sold
- grid imports
- total cost
- P2P savings

---

## 🧠 Market Logic

The simulator performs the following steps every time step:

1. Generate **solar power output**
2. Calculate **consumer demand**
3. Determine **surplus and deficit**
4. Build **order book (bids & offers)**
5. Match trades using a **market clearing algorithm**
6. Update **price discovery chart**
7. Perform **financial settlement**

---

## 🖥️ Installation

```bash
git clone https://github.com/yourusername/p2p-energy-exchange.git
cd p2p-energy-exchange
pip install -r requirements.txt
