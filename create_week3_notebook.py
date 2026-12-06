import nbformat as nbf

nb = nbf.v4.new_notebook()

cells = []

cells.append(nbf.v4.new_markdown_cell("""
# FinSight Wealth Platform
## Week 3: Data Pipeline and Baseline Portfolio Optimization

**Objective:** Build a financial data pipeline and a baseline Mean-Variance portfolio optimizer.

### Topics
1. Dataset ingestion
2. Data preprocessing
3. Historical return calculation
4. Portfolio optimization
5. Risk and return evaluation
6. Visualization
"""))

cells.append(nbf.v4.new_code_cell("""
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns

from src.data_pipeline import prepare_data
from src.baseline_optimizer import BaselineOptimizer

pd.set_option("display.max_columns", None)
"""))

cells.append(nbf.v4.new_markdown_cell("""
## 1. Data Ingestion

Load the provided portfolio and risk profile datasets.
The market signals dataset is optional for this baseline.
"""))

cells.append(nbf.v4.new_code_cell("""
datasets = prepare_data()

for name, df in datasets.items():
    print(name, df.shape)
    display(df.head())
"""))

cells.append(nbf.v4.new_markdown_cell("""
## 2. Data Preprocessing

Identify investable assets and exclude the NIFTY 50 market benchmark.
"""))

cells.append(nbf.v4.new_code_cell("""
portfolio = datasets["portfolio"]

numeric = portfolio.select_dtypes(include=np.number)

excluded = {
    "year", "month", "day", "id", "index",
    "market_nifty50", "nifty50", "benchmark"
}

assets = [
    col for col in numeric.columns
    if col.lower() not in excluded
]

prices = numeric[assets].copy()
prices = prices.replace([np.inf, -np.inf], np.nan)
prices = prices.ffill().bfill()

returns = prices.pct_change().dropna()

print("Investable assets:", assets)
print("Returns shape:", returns.shape)
display(returns.head())
"""))

cells.append(nbf.v4.new_markdown_cell("""
## 3. Exploratory Data Analysis

Calculate annualized returns, volatility and correlations.
"""))

cells.append(nbf.v4.new_code_cell("""
annual_returns = returns.mean() * 252
annual_volatility = returns.std() * np.sqrt(252)

asset_summary = pd.DataFrame({
    "Annual Return": annual_returns,
    "Annual Volatility": annual_volatility
})

display(asset_summary)
"""))

cells.append(nbf.v4.new_code_cell("""
plt.figure(figsize=(10, 7))
sns.heatmap(returns.corr(), annot=True, cmap="coolwarm", fmt=".2f")
plt.title("Asset Return Correlation")
plt.tight_layout()
plt.show()
"""))

cells.append(nbf.v4.new_markdown_cell("""
## 4. Baseline Portfolio Optimization

Use Mean-Variance Optimization with long-only allocation constraints.
"""))

cells.append(nbf.v4.new_code_cell("""
optimizer = BaselineOptimizer(
    returns,
    risk_free_rate=0.0,
    max_weight=0.35
)

profiles = [
    "conservative",
    "moderate",
    "aggressive",
    "very_aggressive"
]

results = []

for profile in profiles:
    result = optimizer.optimize(profile)
    results.append(result)

metrics = pd.DataFrame([
    {
        "Profile": r["profile"],
        "Expected Return": r["expected_return"],
        "Annualized Risk": r["risk"],
        "Sharpe Ratio": r["sharpe_ratio"]
    }
    for r in results
])

display(metrics)
"""))

cells.append(nbf.v4.new_markdown_cell("""
## 5. Asset Allocation
"""))

cells.append(nbf.v4.new_code_cell("""
allocations = pd.DataFrame([
    {"Profile": r["profile"], **r["weights"]}
    for r in results
])

display(allocations)
"""))

cells.append(nbf.v4.new_markdown_cell("""
## 6. Risk vs Expected Return
"""))

cells.append(nbf.v4.new_code_cell("""
plt.figure(figsize=(10, 6))

for r in results:
    plt.scatter(
        r["risk"] * 100,
        r["expected_return"] * 100,
        s=120,
        label=r["profile"]
    )

plt.xlabel("Annualized Risk (%)")
plt.ylabel("Expected Return (%)")
plt.title("FinSight Risk vs Return")
plt.legend()
plt.grid(alpha=0.3)
plt.show()
"""))

cells.append(nbf.v4.new_markdown_cell("""
## 7. Evaluation and Conclusion

The baseline model provides four portfolio configurations.

Evaluation metrics:
- Annualized expected return
- Annualized portfolio volatility
- Sharpe ratio

The risk-free rate is assumed to be zero. The model uses historical
data and does not account for transaction costs, taxes or future
market uncertainty.

This baseline will be used for comparison with improved models
during Week 6 experimentation.
"""))

nb["cells"] = cells
nb["metadata"] = {
    "kernelspec": {
        "display_name": "Python 3",
        "language": "python",
        "name": "python3"
    }
}

nbf.write(nb, "notebooks/FinSight_Week3_Baseline.ipynb")

print("Week 3 Jupyter Notebook created successfully.")
