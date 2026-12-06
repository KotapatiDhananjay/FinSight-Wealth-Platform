# Week 1 - System Architecture

## Architecture Flow

Investor
  -> Streamlit Dashboard
  -> FastAPI Backend
  -> Portfolio Optimization Module
  -> Historical Financial Data
  -> Portfolio Allocation and Performance Results

## Main Components

1. User Interface: Collects investor capital and risk profile.
2. API Layer: Receives optimization requests and returns results.
3. Data Layer: Loads historical asset prices and investor profiles.
4. Optimization Layer: Calculates portfolio allocations.
5. Evaluation Layer: Measures return, volatility and Sharpe ratio.

## Limitation
The supplied investment universe consists of equities. Constraints requiring
non-equity assets need additional data.
