# On-chain Guestbook

## Overview

You deploy a dead-simple on-chain guestbook to the Avalanche Fuji testnet and put a live web app in front of it. Anyone can call `sign(message)`; the wall fills in live, with transaction links to Snowtrace when available. Every entry is permanent, publicly readable, and owned by the wallet that wrote it. There is no admin function that can edit or wipe it.

The contract is [`Guestbook.sol`](../assets/Guestbook.sol). The full project (Foundry contracts, tests, deploy script, and the Next.js app) lives in the [code repository](https://github.com/ahmedali8/avalancheteam1-builders-brunch-workshops/tree/main/packages/guestbook):

```text
packages/guestbook/
├── contracts/     Foundry: Solidity 0.8.36, forge-std, bun-managed deps
└── app/           Next.js + wagmi + RainbowKit + viem + Tailwind + Biome
```

## Learning objectives

- Read a small contract that stores user-owned data and emits an event per write.
- Test, deploy, and verify a contract on Fuji with Foundry, without a plaintext private key on disk.
- Connect a Next.js app to the contract with wagmi and RainbowKit.
- Build a live feed from a paginated read plus an event subscription, with no indexer.

## Prerequisites

- Completed [Getting Started with Avalanche](../../getting-started/en/README.md): a wallet on Fuji with test AVAX.
- A **throwaway** wallet funded from the [Fuji faucet](https://go.team1.network/faucet). The faucet gives one claim per account per 24 hours, so if you already claimed today, send it some test AVAX from your Getting Started wallet instead. Never use a wallet that holds real funds in a workshop.
- [Foundry](https://getfoundry.sh) (`forge`, `cast`): `curl -L https://getfoundry.sh/install | bash`, then open a new terminal and run `foundryup`
- [Bun](https://bun.com/docs/installation): `curl -fsSL https://bun.sh/install | bash`
- [just](https://just.systems/man/en/packages.html), the task runner for the contracts: `brew install just` on macOS, `apt install just` on Debian 13 or Ubuntu 24.04, or `cargo install just`

## Workshop

### Part 1: Read the contract

Open [`Guestbook.sol`](../assets/Guestbook.sol). It has three parts:

- **Storage.** An `Entry` struct (`signer`, `message`, `timestamp`) in a private array. `signer` is `msg.sender`, which is what makes each entry owned by its wallet.
- **`sign(string message)`.** Rejects empty messages and anything over `MAX_MESSAGE_LENGTH` (280 bytes), appends the entry, and emits `Signed`. The length cap bounds the gas per call.
- **Reads.** `total()` for the counter, and `getEntries(offset, limit)` which returns a newest-first page. Paginating keeps every read bounded no matter how large the wall grows.

Notice what is missing: no owner, no `delete`, no upgrade. Nobody, including the deployer, can change an entry after it is written.

### Part 2: Get the code and run the tests

The Bun command installs the workspace dependencies and pins the Guestbook app to Next.js 16.5.3, which includes the [December security fixes](https://nextjs.org/blog/december-2026-security-release).

```sh
git clone https://github.com/ahmedali8/avalancheteam1-builders-brunch-workshops
cd avalancheteam1-builders-brunch-workshops
bun add --cwd packages/guestbook/app --exact next@16.5.3 --ignore-scripts
cd packages/guestbook/contracts
just test                      # 7 tests, all green
```

Bun also installs the Solidity dependencies. Foundry looks for `forge-std/` in `node_modules` using the settings in `foundry.toml` and `remappings.txt`.

### Part 3: Deploy to Fuji

Import your throwaway key into Foundry's encrypted keystore, so it is never written to `.env` or the repo:

```sh
just wallet-import             # paste the key once, set a password
cp .env.example .env           # set DEPLOYER_ADDRESS to the address wallet-import printed
```

`.env` holds only public values: `FUJI_RPC_URL` (the public endpoint works) and `DEPLOYER_ADDRESS`. It is git-ignored.

Simulate, then deploy:

```sh
just deploy-fuji               # dry run, no transaction sent
just deploy-fuji-live          # prints "Guestbook deployed at: 0x…"
```

Copy the printed address. The app needs it.

Verify the source on Snowtrace so anyone can read what they are about to sign. Snowtrace is powered by Routescan, which needs no API key:

```sh
just verify-fuji 0xYourAddress
```

Verification is deliberately a separate step. Bundling `--verify` into the deploy would let a flaky explorer API fail the recipe after the contract is already on chain.

The repo compiles with Solidity 0.8.36 and `evm_version = "prague"`. The C-Chain runs Cancun. For this contract, `prague` compiles to the same bytecode as `cancun`, so the deployed contract is fine. But `forge test` then simulates a fork Fuji doesn't run, so local gas numbers can differ from Fuji. If you want them to match, set `evm_version = "cancun"` in `foundry.toml`.

### Part 4: Run the app

```sh
cd ../app
cp .env.local.example .env.local   # replace the prefilled NEXT_PUBLIC_GUESTBOOK_ADDRESS_FUJI with your address
bun run dev                        # http://localhost:3000
```

The example file comes with the author's contract address. If you keep it, you sign on the author's guestbook, not yours.

Connect a wallet (Core or MetaMask), type a message, and hit **Sign**. The entry lands on the wall once the receipt confirms, usually within a few seconds on Fuji. If a transaction link appears, click it to open Snowtrace. If the link is missing, search for your contract address on [Snowtrace](https://testnet.snowtrace.io) and open the transaction from its list.

The feed has no indexer. It reads `getEntries` directly and watches the `Signed` event for live updates. Transaction links come from a 2000-block `Signed` log scan, because a contract cannot return its own transaction hash. Entries older than that render without a link. The public Fuji RPC now caps `eth_getLogs` at 100 blocks (checked on 2026-12-09), so with it the scan fails and no entry gets a link. The wall itself still works. For links, set `NEXT_PUBLIC_FUJI_RPC_URL` in `.env.local` to a browser-safe RPC URL that allows 2000-block log queries and contains no secret credentials.

**Facilitators:** Since the Helicon upgrade (September 2026, ACP-194), the C-Chain accepts a block first and executes it right after. The receipt appears once the block is executed, so the wall still updates within seconds. The `finalized` block tag now lags `latest` by at least 5 seconds.

### Part 5: Sign it together

Share the app URL (or a QR code) with the room and have everyone sign from their own wallet. Watch the feed fill live, and open available transaction links on Snowtrace to see who signed what. If links are unavailable, look up the contract address there.

### Optional: Run it locally on anvil

No faucet, no testnet. Two terminals in `contracts/`:

```sh
just anvil                     # terminal 1: local node, chain id 31337, 1s block time
just deploy-local              # terminal 2: deploys with anvil's public dev account #0
```

On a fresh anvil the address is `0x5FbDB2315678afecb367f032d93F642f64180aa3`. Put it in `.env.local` as `NEXT_PUBLIC_GUESTBOOK_ADDRESS_LOCAL`, then point your wallet at `http://127.0.0.1:8545` (chain id `31337`). To check the contract without the app, run `just smoke-local 0x5FbDB2315678afecb367f032d93F642f64180aa3`.

## Exercises

1. **Break it.** Call `sign("")` with `cast send` and read the `InvalidMessageLength` revert.
2. **Paginate.** Call `getEntries` with `cast call` and different `offset` and `limit` values. What does it return when `offset` is past the end?
3. **Stretch.** Add a `tip` so signers can attach AVAX to their entry. What new risks does holding funds introduce?

## Next steps

- Compare this with [Build Your First dApp](../../build-your-first-dapp/en/README.md), which calls a contract from a single HTML page with no framework.
- Add an indexer once the wall outgrows the 2000-block log window.

## Resources

- [Code repository](https://github.com/ahmedali8/avalancheteam1-builders-brunch-workshops/tree/main/packages/guestbook)
- [Foundry book](https://getfoundry.sh)
- [wagmi v2 documentation](https://2.x.wagmi.sh) (the app uses wagmi 2, because RainbowKit 2 requires it; wagmi.sh now documents v3)
- [RainbowKit documentation](https://rainbowkit.com/docs/introduction)
- [Snowtrace testnet](https://testnet.snowtrace.io)
- [Fuji faucet](https://go.team1.network/faucet)
- [Avalanche documentation](https://go.team1.network/docs)
