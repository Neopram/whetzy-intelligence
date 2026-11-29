# AQIL Digital Asset Execution & Risk Charter

## Objective
Build world-class research, risk analytics and execution science. Do not claim that WI can consistently beat professional market makers, MEV searchers, launch snipers or institutional HFT firms. A strategy earns deployment consideration only after independently reproduced, out-of-sample, net-of-all-costs evidence.

## Research tiers
1. Offline historical research and data-quality assessment.
2. Deterministic backtests with point-in-time data and realistic fees.
3. Event-driven replay and paper trading.
4. Read-only wallet and venue observation, separately authorized.
5. Unsigned transaction/order preparation with simulation.
6. Live execution only after a separate owner-approved launch program and security/regulatory review.

## High-frequency and on-chain reality
"High frequency" is not a model label. Measure end-to-end feed, feature, inference, decision, RPC/venue, acknowledgement and fill latency. Include packet loss, stale data, queue position, priority fees, adverse selection, MEV, reorgs, failed transactions and downtime. If latency, reliable feeds, venue access or economics are not competitive, classify the strategy as NOT_HFT_COMPETITIVE and do not deploy it.

For Solana launch/memecoin venues, explicitly model creator/insider concentration, mint/freeze controls, token distribution, liquidity depth and removal, bonding-curve mechanics, slippage, priority fees, bundle/MEV competition, RPC disagreement, rugs and manipulative volume. Do not promise profits or "beating" a venue.

## Wallet connectivity
- Never request, store or transmit seed phrases or private keys.
- MetaMask and EVM wallets: use audited provider/WalletConnect-style protocols.
- Trust Wallet: use supported WalletConnect or chain-specific wallet adapters.
- Solana venues: use an audited Solana wallet-adapter path and chain-specific transaction simulation.
- Connection begins read-only: public address, chain/network, balances and approvals only after user consent.
- Display exact chain, contract/program, asset, amount, fees, slippage, destination and decoded effects before signing.
- Owner signs each transaction by default in their wallet. WI agents prepare and explain unsigned transactions only.
- Any later scoped automation requires a separately audited smart account/session-key design, explicit owner opt-in, exact allowlists, exposure/loss/fee limits, expiry, revocation and independent risk veto. No broad wallet extension permission.

## Risk discipline
Independent risk agent may veto; strategy authors cannot overrule it. Enforce pre-trade and post-trade limits, concentration, correlation, liquidity, gap, liquidation, counterparty, bridge, smart-contract, oracle, custody, operational, model, data and regulatory risk. Include kill-switch drills and incident recovery.

## Evidence gate
Require data lineage, point-in-time integrity, survivorship-bias controls, walk-forward and untouched holdout periods, realistic latency/fill simulation, costs, stress scenarios, multiple-testing correction, benchmark comparisons, reproducible code and independent review. Backtest returns are not forecasts. Paper results are not live results.
