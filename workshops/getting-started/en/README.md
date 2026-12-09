# Getting Started with Avalanche

## Overview

In this workshop you set up a wallet, get test AVAX from the Fuji testnet faucet, send your first transaction, and read it back on a block explorer. By the end you understand what the Primary Network is, why Avalanche has more than one chain, and where smart contracts live.

## Learning objectives

- Explain the Primary Network and its three chains (P-Chain, X-Chain, C-Chain) in one sentence each.
- Install Core wallet and switch it to the Fuji testnet.
- Fund an address from the faucet and send a transaction.
- Find a transaction and an address on the Fuji explorer.
- Add the Fuji C-Chain to any EVM wallet by RPC URL and chain ID.

## Prerequisites

- A laptop with Chrome, Brave, or Firefox.
- No prior blockchain experience. No prior funds.

## Workshop

### Part 1: What is Avalanche? (10 min)

Avalanche is a network of blockchains. The **Primary Network**, validated by AVAX stakers, has three chains:

| Chain | Purpose | You use it for |
|---|---|---|
| P-Chain | Platform: validators, staking, creating new blockchains | Staking, launching an L1 |
| X-Chain | Exchange: fast asset transfers | Rarely, today |
| C-Chain | Contract: an EVM chain | Almost everything: dApps, tokens, NFTs |

Beyond the Primary Network, anyone can launch their own **Avalanche L1** (formerly called a Subnet) with its own validators, gas token, and rules. L1 validators only track the P-Chain and pay a P-Chain fee. The `build-your-first-dapp` workshop stays on the C-Chain. Later workshops cover L1s.

Two networks matter for you:

- **Mainnet**: real AVAX, real value.
- **Fuji testnet**: free test AVAX, same software. Everything in this workshop happens on Fuji.

### Part 2: Install Core wallet (10 min)

1. Install the Core browser extension from <https://go.team1.network/core>.
2. Create a new wallet. Write the recovery phrase on paper. Never type it into a website.
3. Click the gear icon (Settings) → turn on **Testnet mode**. The balance now shows Fuji.
4. Copy your C-Chain address (starts with `0x`).

If you already use MetaMask or another EVM wallet, add Fuji manually instead:

| Field | Value |
|---|---|
| Network name | Avalanche Fuji C-Chain |
| RPC URL | `https://api.avax-test.network/ext/bc/C/rpc` |
| Chain ID | `43113` |
| Currency symbol | `AVAX` |
| Explorer | `https://testnet.snowtrace.io` |

### Part 3: Create a Builder Hub account (5 min)

The Avalanche Builder Hub is where the documentation, the academy courses, and the faucet live. Create an account at https://go.team1.network/builderhub and sign in. You need it for the next step and for every later workshop.

### Part 4: Get test AVAX (5 min)

1. Open the faucet at https://go.team1.network/faucet and sign in.
2. Connect Core (Testnet mode on). Click **Request tokens** on the Fuji **C-Chain** card. The tokens go to the connected wallet.
3. Within a minute the balance in Core updates.

The faucet sends 0.5 AVAX, once per account per 24 hours, and only to an address that holds 1 AVAX or less. Later workshops reuse this wallet, so keep it.

### Part 5: Send a transaction (5 min)

1. Pair up. Exchange addresses.
2. In Core, click **Send**, paste your partner's address, send 0.1 AVAX.
3. Note the transaction hash Core shows you.
4. Open https://testnet.snowtrace.io and paste the hash. Find:
   - the block number
   - the gas used and the fee paid
   - the `from` and `to` addresses
5. Click your address. You now see every transaction it was part of. This is public, forever.

Discussion: what does "finality" mean here, and how long did it take?

**Facilitators:** Since the Helicon upgrade (September 2026, ACP-194), the C-Chain accepts a block first and executes it right after. Accepted is final: the block can't be reverted. The receipt appears once the block is executed. In JSON-RPC, `latest` is the last executed block and `finalized` is the last settled block. Settled lags executed by at least 5 seconds, so `finalized` trails `latest` by a few blocks.

### Part 6: Read the chain without a wallet (10 min)

Every wallet talks to a node over JSON-RPC. You can do the same with `curl`:

```sh
curl -s https://api.avax-test.network/ext/bc/C/rpc \
  -H 'content-type: application/json' \
  -d '{"jsonrpc":"2.0","id":1,"method":"eth_getBalance","params":["0xYOUR_ADDRESS","latest"]}'
```

The result is your balance in wei, as a hex string. Divide by 10^18 to get AVAX.

Try `eth_blockNumber` and `eth_chainId` too. Every dApp frontend you will ever build does exactly this under the hood.

## Exercises

1. **Chain ID check.** Call `eth_chainId` and convert the hex result to decimal. Does it match the table in Part 2?
2. **Fee math.** For your Part 5 transaction, compute fee = gas used × gas price from the explorer page. Compare with the fee shown.
3. **Explorer hunt.** Find the most recent block on Fuji. How many transactions did it contain? How many seconds since the previous block?
4. **Stretch.** Add Fuji to a second wallet (MetaMask) and import the same recovery phrase. Confirm both wallets show the same address and balance. Then delete that wallet again.

**Facilitators (Exercise 2):** Since Helicon, a transaction pays for at least half its gas limit: gas charged = max(gas used, gas limit / 2). The "gas used" in the receipt and on the explorer is already this charged gas, so the math still matches. A wallet that sets a high gas limit pays for at least half of it.

## Next steps

- Continue with [Build Your First dApp](../../build-your-first-dapp/en/README.md): deploy a contract to Fuji and call it from a web page.
- Read the Avalanche architecture overview in the documentation linked below.

## Resources

- [Avalanche documentation](https://go.team1.network/docs)
- [Core wallet](https://go.team1.network/core)
- [Builder Hub](https://go.team1.network/builderhub)
- [Fuji faucet](https://go.team1.network/faucet)
- [Fuji explorer (Snowtrace)](https://testnet.snowtrace.io)
- [Public RPC endpoints](https://build.avax.network/integrations#RPC%20Endpoints)
