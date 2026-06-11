"""Vertical taxonomy for KOL classification. Covers all major Web3 verticals."""

VERTICALS = {
    "perps":              "Perpetuals & derivatives trading",
    "spot-dex":           "Spot DEXs & trading aggregation",
    "lending-borrowing":  "Lending, borrowing & credit markets",
    "rwa":                "Real-world assets & tokenization",
    "stablecoins":        "Stablecoins & payments",
    "prediction-markets": "Prediction markets & event trading",
    "yield-restaking":    "Yield, staking & restaking",
    "l1-l2-infra":        "L1/L2 chains & infrastructure",
    "ai-crypto":          "AI x crypto",
    "wallets":            "Wallets & onboarding",
    "gaming-nft":         "Gaming, NFTs & consumer",
    "security":           "Security & audits",
    "macro-research":     "Macro, research & data",
    "general":            "General crypto / broad audience",
}

# Keyword seeds used by the heuristic classifier (Claude chain refines these).
KEYWORDS = {
    "perps":              ["perps", "perp dex", "funding rate", "leverage", "liquidation", "open interest", "basis trade"],
    "spot-dex":           ["dex", "swap", "amm", "liquidity pool", "aggregator", "order book"],
    "lending-borrowing":  ["lending", "borrow", "collateral", "money market", "aave", "morpho", "interest rate", "looping"],
    "rwa":                ["rwa", "real world assets", "tokenized", "treasuries", "t-bills", "private credit", "tokenization"],
    "stablecoins":        ["stablecoin", "usdc", "usdt", "peg", "yield-bearing stable", "payments"],
    "prediction-markets": ["prediction market", "forecast", "odds", "event contract", "polymarket", "kalshi"],
    "yield-restaking":    ["yield", "staking", "restaking", "lst", "lrt", "points", "airdrop farming", "apy"],
    "l1-l2-infra":        ["l1", "l2", "rollup", "zk", "sequencer", "mainnet", "testnet", "throughput", "tps"],
    "ai-crypto":          ["ai agent", "ai x crypto", "inference", "compute", "llm", "agentic"],
    "wallets":            ["wallet", "self-custody", "seed phrase", "account abstraction", "onboarding"],
    "gaming-nft":         ["nft", "gaming", "play to earn", "mint", "collection"],
    "security":           ["exploit", "audit", "vulnerability", "rug", "hack", "post-mortem"],
    "macro-research":     ["macro", "fed", "cpi", "etf flows", "onchain data", "research report"],
    "general":            ["crypto", "bitcoin", "ethereum", "altcoin", "bull market", "bear market"],
}
