# Build Your First dApp

## Overview

You write a small Solidity contract - a shared counter: one number anyone can read, anyone can increment by one, and only the deployer can reset to zero, announcing every increment as an event - deploy it to the Fuji C-Chain with Foundry, and call it from a single HTML page through your wallet. No framework, no build step. When you are done you have seen the whole path a transaction takes: browser → wallet → RPC node → contract → event → browser.

![Architecture: index.html talks to the wallet, the wallet talks to Fuji](../assets/architecture.svg)

## Learning objectives

- Compile and deploy a contract with Foundry.
- Read contract state and send a transaction with `cast`.
- Verify a contract on Snowtrace so others can read its source.
- Call a contract from a web page with ethers.js, and react to its events.
- Explain the difference between a read (free, instant) and a write (signed, paid, confirmed).

## Prerequisites

- Completed [Getting Started with Avalanche](../../getting-started/en/README.md): wallet on Fuji with test AVAX.
- A terminal and a text editor (e.g. VS Code).
- python3

## Workshop

### Part 1: Install Foundry (5 min)

[Foundry](https://getfoundry.sh) is the toolchain you use for the rest of the workshop: `forge` compiles, deploys and verifies, `cast` talks to a chain from the terminal.

```sh
curl -L https://getfoundry.sh/install | bash
```

Open a new terminal so your shell picks up `~/.foundry/bin`, then install Foundry:

```sh
foundryup
forge --version
```

On Windows, run this inside WSL.

### Part 2: Write the contract (10 min)

Create the project:

```sh
forge init counter && cd counter && rm src/Counter.sol test/Counter.t.sol script/Counter.s.sol
```

The `rm` deletes only the three sample files `forge init` generates, and it runs only if the project was created and you are inside it.

Pin the compiler before building. Solidity 0.8.30 and newer default to Prague or newer, but the Avalanche C-Chain runs Cancun. `forge init` already wrote a `[profile.default]` table into `foundry.toml`. Add these two lines under it:

```toml
solc = "0.8.28"
evm_version = "cancun"   # the C-Chain runs Cancun
```

Now write `src/Counter.sol` yourself, in three passes. Run `forge build` after each one - a contract that does not compile teaches you more at 5 lines than at 50.

**Pass 1 - state.** A number anyone can read.

```solidity
// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract Counter {
    uint256 public count;
}
```

`public` on a state variable makes the compiler generate a `count()` getter for you. That is the whole read side of your dApp.

**Pass 2 - behaviour and an event.** Add inside the contract:

```solidity
    event Incremented(address indexed by, uint256 newCount);

    function increment() external {
        count += 1;
        emit Incremented(msg.sender, count);
    }
```

`msg.sender` is whoever signed the transaction. The event is how the outside world hears about the change without polling - Part 6 subscribes to it.

**Pass 3 - access control.** The counter is public, but resetting it should not be. Add a constructor and a guarded function:

```solidity
    address public immutable owner;

    constructor() {
        owner = msg.sender;
    }

    function reset() external {
        require(msg.sender == owner, "only owner");
        count = 0;
    }
```

`immutable` is set once at deployment and then baked into the bytecode: cheaper to read than storage, impossible to change afterwards.

Compare with the reference version in [`Counter.sol`](../assets/Counter.sol) - yours should match, ordering aside. Three questions for your neighbour:

1. Why is `owner` `immutable` and not a normal state variable?
2. What does `emit` actually do, and who can see it?
3. What happens if someone who is not the owner calls `reset()`?

### Part 3: Deploy to Fuji (10 min)

Deploying costs gas, so you need a funded account that Foundry can sign with. Use a **dedicated testnet-only account** for this workshop, and use the same account in the browser in Part 6, so you are the contract owner when you try the exercises.

Create it in Core: account selector → **Add account** → create a new account. Then fund it: in Core, switch to your Getting Started account and send 0.2 AVAX to the new address. The faucet allows one claim per Builder Hub account per 24 hours, so a second claim on the same day fails. Check it arrived:

```sh
cast balance <your-address> --rpc-url https://api.avax-test.network/ext/bc/C/rpc --ether
```

Foundry needs the account's private key to sign. Anyone holding that key controls the account, so do not paste it into a `.env` file or a command line, where it ends up in plain text on disk and in your shell history. Store it in an encrypted Foundry keystore instead. Show the new account's key in Core (Settings → Advanced → Show private key) and import it:

```sh
cast wallet import workshop --interactive
```

Paste the key when asked (the input stays hidden), then choose a password. Foundry encrypts the key into `~/.foundry/keystores/workshop` and asks for that password whenever a command signs. Check that it prints your Core address:

```sh
cast wallet address --account workshop
```

Already have a funded, testnet-only account from [Getting Started](../../getting-started/en/README.md)? You can import that one the same way instead.

Save the RPC endpoint in a shell variable, so you do not paste it into every command:

```sh
RPC=https://api.avax-test.network/ext/bc/C/rpc
```

Now deploy:

```sh
forge create src/Counter.sol:Counter --rpc-url $RPC --account workshop --broadcast
```

Note the `Deployed to:` address. Open it on https://testnet.snowtrace.io. The contract exists, but the explorer only shows bytecode.

### Part 4: Talk to it from the terminal (5 min)

```sh
COUNTER=0x...   # your 'Deployed to:' address

cast call $COUNTER "count()(uint256)" --rpc-url $RPC            # read: free, no wallet
cast send $COUNTER "increment()" --rpc-url $RPC --account workshop   # write: signed, paid
cast call $COUNTER "count()(uint256)" --rpc-url $RPC
```

### Part 5: Verify the source (15 min)

On-chain a contract is only bytecode - nobody can tell what it does, and no explorer can offer a working call button. Verifying uploads your source and proves it compiles to exactly that bytecode, so anyone can read what they are about to sign.

Snowtrace is powered by Routescan, which verifies through an Etherscan-compatible endpoint per chain:

```sh
forge verify-contract $COUNTER src/Counter.sol:Counter \
  --chain 43113 \
  --verifier-url 'https://api.routescan.io/v2/network/testnet/evm/43113/etherscan' \
  --etherscan-api-key verifyContract \
  --compiler-version 0.8.28 --watch
```

Reload the Snowtrace page. The **Contract** tab now shows your source and lets anyone call `count()` from the browser. Verification is what turns "trust me" into "read it yourself".

### Part 6: The web page (15 min)

Save [`index.html`](../assets/index.html) as `web/index.html` in your project and set `ADDRESS` to your contract. It gets its own folder on purpose: `python3 -m http.server` serves everything below the directory you start it in, and the page needs nothing else from your project.

```sh
mkdir -p web   # then put index.html in it
cd web && python3 -m http.server 8000
```

Open http://localhost:8000, click **Increment**, approve in your wallet, watch the count change.

Now read the file. Find where each of these happens and mark it with a comment:

- the contract is **read** without a signer
- the wallet is asked to **switch to Fuji**
- the transaction is **signed** and **sent**
- the page **waits for confirmation**
- the page **listens for events** from other people's transactions

Have everyone in the room click Increment on the same contract address. The status line shows every increment, whoever sent it.

## Exercises

1. **Access control.** Add a `reset` button that only appears when the connected account is the owner. Hint: add `"function owner() view returns (address)"` to the ABI.
2. **Gas.** Deploy a second Counter. Compare the deployment gas with the gas of one `increment()` call. Why is the ratio so large?
3. **Break it.** Call `reset()` from a non-owner account with `cast send`. Read the revert reason from the output.
4. **Stretch.** Replace `count += 1` with `count += amount` and a parameter. Redeploy, update the ABI in `index.html`, add an input field.

## Next steps

- Move the contract into a Foundry test (`forge test`) before adding more features.
- Try the same deployment on your own Avalanche L1 in a follow-up workshop.
- Build a full-stack version with Next.js and wagmi in the [On-chain Guestbook](../../guestbook/en/README.md) workshop.

## Resources

- [Foundry book](https://getfoundry.sh)
- [ethers.js v6 documentation](https://docs.ethers.org/v6/)
- [Snowtrace testnet](https://testnet.snowtrace.io)
- [Fuji faucet](https://go.team1.network/faucet)
- [Routescan: verifying with Foundry](https://info.routescan.io/en/articles/11992459-deploying-and-verifying-contracts-foundry)
- [Avalanche Foundry quickstart](https://build.avax.network/academy/blockchain/solidity-foundry/03-smart-contracts/03-foundry-quickstart)
- [Avalanche documentation](https://go.team1.network/docs)
