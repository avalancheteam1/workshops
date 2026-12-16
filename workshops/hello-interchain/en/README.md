# Hello, Interchain: Your First Cross-chain Message

## Overview

An Avalanche L1 is its own chain, with its own validators and its own gas token. On its own it can't see the C-Chain, and the C-Chain can't see it. Interchain Messaging (ICM) is the part of Avalanche that lets them talk. It's built into the network, so there is no outside bridge company holding the keys.

In this workshop you launch an L1 on your laptop, deploy one contract on the C-Chain and one on your L1, and send the string `hello` from the first to the second. Then you follow the message through every step, and try three ways to break it. Every step is one command, with the output you should see under it.

This is the same mechanism that [Tesseract](https://build.avax.network/integrations/tesseract), a trading platform, uses to connect liquidity on the C-Chain with liquidity on L1s. A token bridge is a message with an amount in it. Learn how a plain string travels, and the rest of the interchain stack (token transfers, cross-chain calls) is the same thing with a different payload.

## Learning objectives

- Explain in plain words the four steps of an ICM message: sign, collect, deliver, verify.
- Launch a local L1 with ICM and a relayer, using avalanche-cli.
- Send a message from the C-Chain to an L1 with `TeleporterMessenger`, and receive it with `receiveTeleporterMessage`.
- Write the three checks every receiver needs, and show what happens when a check fails.
- Say what the relayer can do (delay or drop a message) and what it can't do (change one).

## Prerequisites

- Completed [Build Your First dApp](../../build-your-first-dapp/en/README.md). You should be comfortable with `forge create`, `cast send` and `cast call`.
- macOS or Linux. avalanche-cli does not run on Windows itself, but it runs fine inside WSL, a Linux system built into Windows. Windows users: follow [Windows only: set up WSL first](#windows-only-set-up-wsl-first) at the start of Part 2.
- [Foundry](https://getfoundry.sh). Tested with 1.10.1.
- [jq](https://jqlang.org/download/): `brew install jq` on macOS, `sudo apt install jq` on Ubuntu and WSL.
- At least 2 GB of free disk space, for AvalancheGo and the local network's data.

No test AVAX and no faucet. Everything runs on your machine.

**Facilitators:** Part 2 downloads avalanche-cli and AvalancheGo. Have participants finish Part 2 before the session, or the first 15 minutes go to slow Wi-Fi. Windows users need it most: installing WSL takes a restart, and you don't want 20 laptops rebooting during the talk.

## Workshop

### Part 1: How a message travels (10 min)

Two chains, two contracts, and three helpers in the middle:

| Piece | Where it lives | What it does |
|---|---|---|
| `HelloSender` | C-Chain | Your contract. Hands the message to the messenger. |
| `TeleporterMessenger` | Both chains, same address | The ICM contract. Numbers each message, sends and receives it. |
| Validators | The source chain | Each one signs the message with its BLS key (BLS is a signature scheme where many signatures merge into one). |
| Relayer | A normal program, run by anyone | Collects the signatures and sends the message to the other chain. |
| `HelloReceiver` | Your L1 | Your contract. Gets the message and stores it. |

The trip has four steps. The [official docs](https://build.avax.network/docs/cross-chain/avalanche-warp-messaging/overview) call them signing, aggregation, delivery and verification:

1. **Sign.** Your transaction on the C-Chain emits a message. The C-Chain's validators (the Primary Network's validators) sign it.
2. **Collect.** The relayer asks validators for their signatures and merges them into one BLS signature, which is short no matter how many validators signed.
3. **Deliver.** The relayer sends a transaction on your L1 with the message and the merged signature. The relayer pays the gas.
4. **Verify.** Your L1 checks the signature against the validator list it reads from the P-Chain. If validators holding at least 67% of the stake signed, the message is real and the messenger calls your receiver.

The thing to remember: the relayer is a delivery service, not a judge. It can be slow. It can refuse to deliver. It cannot change a message, because the signature would stop matching.

A note on names. The docs now say "ICM" for the protocol (it used to be called Avalanche Warp Messaging, AWM) and "ICM contracts" for the contracts. The contracts themselves are still named `TeleporterMessenger` and `ITeleporterReceiver`, so you will see both words.

### Part 2: Install the tools (15 min, do it before the session)

#### Windows only: set up WSL first

On macOS or Linux, skip to [avalanche-cli](#avalanche-cli) below.

avalanche-cli has builds for macOS and Linux only. On Windows you install WSL (Windows Subsystem for Linux), which runs a real Ubuntu inside Windows, and you do the whole workshop in its terminal. You need Windows 10 version 2004 (build 19041) or newer, or Windows 11.

**1. Install WSL.** Right-click PowerShell, pick **Run as administrator**, and run:

```powershell
wsl --install
```

This installs WSL 2 with Ubuntu, the default. Restart your computer when it finishes.

If the command only prints help text, run `wsl --list --online` to see the available systems, then `wsl --install -d Ubuntu`. If the download sits at 0.0%, use `wsl --install --web-download -d Ubuntu`.

**2. Open Ubuntu.** Type "Ubuntu" in the Start menu. The first launch unpacks files for a minute, then asks you to create a Linux username and password. They are separate from your Windows login. You need the password for `sudo`, and it shows nothing while you type. That's normal.

**3. Install the basics** inside Ubuntu:

```sh
sudo apt update && sudo apt install -y curl git jq
```

**4. Work in your Linux home folder.** Run `cd ~` and keep the workshop files there, not under `/mnt/c/...` (your Windows drive). Microsoft's own advice: "For the fastest performance speed, store your files in the WSL file system if you are working in a Linux command line." The local Avalanche network writes a lot of small files, so this matters.

From here on, every command in this workshop runs in the Ubuntu terminal, never in PowerShell. Ubuntu's shell is bash, so when a step says to add a line to `~/.bashrc`, that's the file you edit.

#### avalanche-cli

**avalanche-cli** launches a full Avalanche network on your laptop, creates your L1, deploys the ICM contracts to it and starts a relayer. Install version 1.9.7:

```sh
curl -sSfL https://raw.githubusercontent.com/ava-labs/avalanche-cli/main/scripts/install.sh | sh -s -- v1.9.7
export PATH=~/bin:$PATH
avalanche --version
```

```text
avalanche version 1.9.7
```

Add the `export PATH` line to your `~/.zshrc` or `~/.bashrc` so it survives a new terminal.

On macOS, the installer also adds two tab-completion lines to `~/.zshrc`. If opening a terminal then prints `command not found: compinit`, zsh hasn't loaded that command. It's harmless, and this one-line fix clears it:

```sh
sed -i '' 's|^rm -f ~/.zcompdump; compinit|autoload -Uz compinit; rm -f ~/.zcompdump; compinit|' ~/.zshrc
```

Be aware: since December 2025 avalanche-cli is in maintenance mode. It still works, and it's the only tool that sets up a local L1 with ICM and a relayer in a single command, which is why this workshop uses it. It gets security fixes only, and its pages were removed from the Avalanche docs in October 2026. If you find an older ICM tutorial that uses `avalanche teleporter msg`, it's out of date.

**Foundry**, if you don't have it from the last workshop:

```sh
curl -L https://foundry.paradigm.xyz | bash
```

The installer puts `foundryup` in `~/.foundry/bin` but does not add that folder to your PATH. Add it yourself (use `~/.bashrc` instead of `~/.zshrc` on Linux and WSL), then install the tools:

```sh
echo 'export PATH="$PATH:$HOME/.foundry/bin"' >> ~/.zshrc
source ~/.zshrc
foundryup
forge --version
```

**The workshop files.** Get the contracts from this repository:

```sh
git clone --depth 1 https://github.com/avalancheteam1/workshops.git
cp -r workshops/workshops/hello-interchain/assets hello-interchain
cd hello-interchain
forge build
```

```text
Compiler run successful!
```

You now have three contracts in `src/`: [HelloSender.sol](../assets/src/HelloSender.sol), [HelloReceiver.sol](../assets/src/HelloReceiver.sol), and [ITeleporter.sol](../assets/src/ITeleporter.sol), which declares the two ICM functions you call. [foundry.toml](../assets/foundry.toml) pins Solidity 0.8.24 and the `shanghai` EVM version, the same target the ICM contracts themselves compile for.

### Part 3: Launch your L1 (10 min)

```sh
avalanche blockchain create hello --evm --proof-of-authority \
  --validator-manager-owner 0x8db97C7cEcE249c2b98bDC0226Cc4C2A57BF52FC \
  --proxy-contract-owner 0x8db97C7cEcE249c2b98bDC0226Cc4C2A57BF52FC \
  --test-defaults --icm --evm-chain-id 2468 --evm-token HELLO
```

This writes the config for an L1 called `hello`: EVM, chain ID 2468, gas token HELLO, ICM switched on. Nothing is running yet.

The address `0x8db9…52FC` is "ewoq", a test key that every Avalanche developer knows. Its private key is public, so it is only ever safe on a local network. `--test-defaults` gives it 1,000,000 HELLO on your L1, and the local C-Chain gives it AVAX. You use it for every transaction today.

Now start it:

```sh
avalanche blockchain deploy hello --local
```

This takes a minute or two. In the output, look for these lines:

```text
ICM Messenger successfully deployed to ...
ICM Registry successfully deployed to ...
✓ ICM is successfully deployed
...
✓ Relayer is successfully deployed
...
✓ L1 is successfully deployed on Local Network
```

One command did a lot. It started a local Avalanche network with its own C-Chain, created your L1 and its validator, deployed `TeleporterMessenger` and a registry on **both** chains, and started a relayer that watches both. On a real network each of those is a separate job.

> **The local network is shared.** avalanche-cli runs one local network per user on your machine. Every local L1 you have ever deployed lives on it. `avalanche network clean` deletes all of them. If you did the [permissioned sealed-bid auction workshop](../../sealed-bid-auctions-permissioned/en/README.md), its chain is on the same network.

### Part 4: Collect the addresses (5 min)

Your contracts need to know where things are. Print the C-Chain details:

```sh
avalanche primary describe --local
```

Copy the `BlockchainID (HEX)` value. Then print your L1's details:

```sh
avalanche blockchain describe hello
```

Copy `BlockchainID (HEX)` and `RPC Endpoint` from this one. The RPC endpoint points at your L1's own node, usually on port 9654, not at the C-Chain's 9650. Now set them in your terminal:

```sh
export PK=0x56289e99c94b6912bfc12adc093c9b51124f0dc54ac7a766b2bc5ccf558d8027   # ewoq, local only
export MESSENGER=0x253b2784c75e510dD0fF1da844684a1aC0aa5fcf
export C_RPC=http://127.0.0.1:9650/ext/bc/C/rpc
export L1_RPC=<RPC Endpoint of hello>
export C_ID=<BlockchainID (HEX) of the C-Chain>
export L1_ID=<BlockchainID (HEX) of hello>
```

These variables live only in this terminal window. Open a new tab and they're gone, and commands fail with `a value is required for '--rpc-url'`. Run the whole block again in the new window, plus `SENDER` and `RECEIVER` once you have them in Part 5.

Two kinds of chain ID, and they're easy to mix up. The EVM chain ID (`2468`) is what wallets use to sign transactions. The blockchain ID is a 32-byte ID that the P-Chain gave your chain when it was created. ICM addresses chains by the blockchain ID.

Check that both chains answer and that the messenger is there:

```sh
cast chain-id --rpc-url $C_RPC
cast chain-id --rpc-url $L1_RPC
cast code $MESSENGER --rpc-url $L1_RPC | head -c 20; echo
```

```text
1337
2468
0x6080...
```

`1337` is the local C-Chain avalanche-cli starts (the `EVM Chain ID` row of `primary describe`). The last line is the start of the messenger's bytecode: a long hex string, cut short here. If it prints just `0x`, there is no contract at that address and ICM is not deployed on your L1. Rerun Part 3.

The messenger has the same address on every chain. It's deployed with a trick (a one-time transaction signed by a throwaway key) that gives the same address everywhere, so contracts never need a lookup table.

### Part 5: Deploy the two contracts (10 min)

The sender goes on the C-Chain:

```sh
forge create src/HelloSender.sol:HelloSender --rpc-url $C_RPC --private-key $PK --broadcast
```

```text
Deployer: 0x8db97C7cEcE249c2b98bDC0226Cc4C2A57BF52FC
Deployed to: 0x...
Transaction hash: 0x...
```

```sh
export SENDER=<the "Deployed to" address>
```

The receiver goes on your L1. It needs to know which chain and which contract it should trust, so you pass both to its constructor. `--constructor-args` must come last on the line:

```sh
forge create src/HelloReceiver.sol:HelloReceiver --rpc-url $L1_RPC --private-key $PK --broadcast \
  --constructor-args $C_ID $SENDER
```

```sh
export RECEIVER=<the "Deployed to" address>
```

Open [HelloReceiver.sol](../assets/src/HelloReceiver.sol) and read `receiveTeleporterMessage`. It has three checks before it stores anything:

1. `msg.sender == MESSENGER`: only the messenger may call it.
2. `sourceBlockchainID == trustedSourceChain`: the message came from the C-Chain.
3. `originSenderAddress == trustedSender`: and from your `HelloSender`, not some other contract.

The messenger delivers for everyone. Check 1 alone means "this came through ICM", not "this came from me". You need all three. Part 8 shows why.

### Part 6: Send hello (10 min)

```sh
TX=$(cast send $SENDER "sendHello(bytes32,address,string)" $L1_ID $RECEIVER "hello from the C-Chain" \
  --rpc-url $C_RPC --private-key $PK --json | jq -r .transactionHash)
echo $TX
```

That is a normal C-Chain transaction. Your sender called the messenger, the messenger emitted the message, and that's where your part ends. Wait about five seconds, then read the receiver on the other chain:

```sh
cast call $RECEIVER "lastMessage()(string)" --rpc-url $L1_RPC
cast call $RECEIVER "received()(uint256)" --rpc-url $L1_RPC
```

```text
"hello from the C-Chain"
1
```

You sent one transaction on the C-Chain and the state of a different chain changed. Nobody sent a transaction on your L1 with your key. The relayer did.

Look at what [HelloSender.sol](../assets/src/HelloSender.sol) filled in:

| Field | Value | Why |
|---|---|---|
| `destinationBlockchainID` | `$L1_ID` | Which chain |
| `destinationAddress` | `$RECEIVER` | Which contract on that chain |
| `feeInfo` | token `0x0`, amount `0` | A tip for the relayer. Zero is allowed: this relayer is yours and works for free. |
| `requiredGasLimit` | `200000` | Gas your receiver gets on the L1 |
| `allowedRelayerAddresses` | empty | Any relayer may deliver |
| `message` | `abi.encode(text)` | Any bytes you like. The receiver decodes them. |

### Part 7: Follow the message (10 min)

**On the C-Chain**, list which contracts wrote logs in your transaction:

```sh
cast receipt $TX --rpc-url $C_RPC --json | jq -r '.logs[].address' | sort -u
```

```text
0x0200000000000000000000000000000000000005
0x253b2784c75e510dd0ff1da844684a1ac0aa5fcf
```

Two contracts wrote logs. Without `sort -u`, the messenger may appear twice: on a chain's first message it also logs that it looked up its own blockchain ID.

`0x253b…5fcf` is the messenger. `0x0200000000000000000000000000000000000005` is the Warp precompile: a contract built into the chain itself, in Go, at a fixed address. Its log is step 1 from Part 1, the message that validators sign. The relayer watches for exactly this log.

**On your L1**, find the delivery:

```sh
cast logs --rpc-url $L1_RPC --from-block 0 --address $MESSENGER "MessageExecuted(bytes32 indexed,bytes32 indexed)"
```

One log comes back. Under `decoded`, `param0` is the message ID and `param1` is the source blockchain ID. Compare `param1` with `echo $C_ID`: they match. The `indexed` words matter: without them cast still finds the log, but warns that it can't decode it. Copy the `transactionHash` from that log and ask who sent it:

```sh
cast tx <transactionHash> from --rpc-url $L1_RPC
```

That address is not ewoq. It's the relayer's own key, which avalanche-cli created and funded with HELLO for gas. Step 3, delivery, was paid by the relayer.

Now read the same delivery from the relayer's side:

```sh
avalanche interchain relayer logs --local --last 20
```

The four steps from Part 1 are all there, in order: `Unpacked warp message` (it found your log on the C-Chain, with your sender and receiver addresses), `Created signed message` (it collected the validator signatures), `Sending transaction` and then `Sent transaction` (two lines back to back, both from its own `senderAddress`, the one `cast tx` just showed), and `Delivered message to destination chain`. The `txID` matches the `transactionHash` of the `MessageExecuted` log.

You may also see `⚠️ operation failed, retrying... error=not found` right after `Sent transaction`. It's harmless: the relayer asked for the receipt a moment before the block existed, then found it on the next try.

### Part 8: Try to break it (15 min)

Before each test, predict the result: will it fail before anything is sent, fail on the L1, or succeed and change nothing? Then run it.

**1. Skip the messenger.** Call the receiver directly, with the correct chain ID and the correct sender filled in. Predict first.

```sh
cast send $RECEIVER "receiveTeleporterMessage(bytes32,address,bytes)" \
  $C_ID $SENDER $(cast abi-encode "f(string)" "sneaky") \
  --rpc-url $L1_RPC --private-key $PK
```

```text
Error: Failed to estimate gas: ... execution reverted: only the messenger can deliver ...
```

cast tried the call while estimating gas, saw the revert, and never sent the transaction. The arguments are only claims. The one thing a caller can't fake is `msg.sender`.

**2. Send through the messenger, but not from your sender.** This time ewoq calls the messenger on the C-Chain directly, addressed to your receiver. The message goes through real ICM, gets signed and delivered. Predict first: will the receiver store `fake hello`?

```sh
cast send $MESSENGER \
  "sendCrossChainMessage((bytes32,address,(address,uint256),uint256,address[],bytes))" \
  "($L1_ID,$RECEIVER,(0x0000000000000000000000000000000000000000,0),200000,[],$(cast abi-encode 'f(string)' 'fake hello'))" \
  --rpc-url $C_RPC --private-key $PK
```

Wait five seconds and read the receiver:

```sh
cast call $RECEIVER "lastMessage()(string)" --rpc-url $L1_RPC
cast call $RECEIVER "received()(uint256)" --rpc-url $L1_RPC
```

```text
"hello from the C-Chain"
1
```

Nothing changed. The message arrived, passed check 1 and check 2, and failed check 3 (unknown sender). The log below doesn't carry the revert reason, but it shows you why it failed. Without that check, anyone on the C-Chain could have written to your contract.

The delivery itself did not revert. The messenger marks the message as received and records the failure:

```sh
cast logs --rpc-url $L1_RPC --from-block 0 --address $MESSENGER \
  "MessageExecutionFailed(bytes32 indexed,bytes32 indexed,(uint256,address,bytes32,address,uint256,address[],(uint256,address)[],bytes))"
```

Look at `param2` under `decoded`: it's the whole message. Its second field is `0x8db9…52FC`, ewoq's wallet. The messenger records whoever called it on the C-Chain as the origin sender, and here that was a wallet, not your `HelloSender`. Nobody can fake that field, which is why check 3 works.

This is how ICM works on purpose. A message is delivered once. If the receiver reverts, the message is stored as failed and anyone can retry it later with `retryMessageExecution`. Here a retry would fail again, which is what you want.

**3. Stop the relayer.** Predict first: if you send while the relayer is down and then start it again, does the message arrive?

```sh
avalanche interchain relayer stop --local
```

```text
✓ Local AWM Relayer successfully stopped for Local Network
```

```sh
cast send $SENDER "sendHello(bytes32,address,string)" $L1_ID $RECEIVER "are you there?" \
  --rpc-url $C_RPC --private-key $PK
```

The C-Chain transaction succeeds. Wait ten seconds and read `lastMessage()` on the L1: still the old text. The message is signed and sitting in a C-Chain log, but nobody is carrying it.

Start the relayer again and check once more:

```sh
avalanche interchain relayer start --local
cast call $RECEIVER "lastMessage()(string)" --rpc-url $L1_RPC
```

```text
✓ Local AWM Relayer successfully started for Local Network
Logs can be found at ~/.avalanche-cli/runs/LocalNetwork/local-relayer/icm-relayer.log
"hello from the C-Chain"
```

Still the old text. The relayer that avalanche-cli configures starts from the newest block when it boots (its `process-missed-blocks` setting is `false`), so it skipped your message. Send a new one and that one arrives:

```sh
cast send $SENDER "sendHello(bytes32,address,string)" $L1_ID $RECEIVER "back online" \
  --rpc-url $C_RPC --private-key $PK
```

Delivery depends on someone running a relayer, and on how they configured it. A production relayer keeps `process-missed-blocks` on, so it catches up after a restart, and apps often run their own or pay a fee so more than one relayer cares.

### Part 9: What this is not (5 min)

| Here | On a real network |
|---|---|
| One validator, on your laptop | Your L1's validators, and the C-Chain's validators. Trust sits with whoever holds 67% of the source chain's stake. |
| Your own relayer, no fee | Run your own relayer, or set `feeInfo` so other relayers get paid to deliver. |
| Messenger address hard-coded | The docs recommend `TeleporterRegistry`, so your contract can move to a newer messenger version. Messengers only talk to the same version. |
| ewoq key, public | A key that is yours and only yours. |

To stop the network and keep its state, run `avalanche network stop`. `avalanche network start` resumes it. `avalanche network clean` deletes the whole local network, including every other local L1.

#### Check yourself

Answer from memory before you open each answer.

<details>
<summary>1. Name the four steps of an ICM message, in order.</summary>

Sign, collect, deliver, verify. Validators sign the message, the relayer collects the signatures into one, the relayer delivers it to the other chain, and that chain verifies the signature before the messenger calls the receiver.
</details>

<details>
<summary>2. A relayer changes one byte of the message before delivering it. Which step catches it?</summary>

Verify. The merged signature was made over the original message, so it no longer matches the changed one. The destination chain rejects the delivery. The relayer can delay or drop a message, but it can't change one.
</details>

<details>
<summary>3. In Part 8, the forged message went through the real messenger. Why did check 3 still stop it?</summary>

The messenger on the C-Chain writes whoever called it into the message as `originSenderAddress`. The attacker's wallet called it, so that field held the wallet's address, not your `HelloSender`. The attacker can't change that field, and the signature covers it.
</details>

## Exercises

1. **Write back.** Make the L1 answer `got it` to the C-Chain. Hint: deploy a second receiver on the C-Chain and a second sender on your L1. The messenger has the same address on your L1, and you already have `$C_ID`. The relayer avalanche-cli started handles both directions. You're done when `cast call <your C-Chain receiver> "lastMessage()(string)" --rpc-url $C_RPC` prints `"got it"`.
2. **Starve the receiver.** Before you run it, predict what happens if `requiredGasLimit` is `5000`. Hint: storing a string costs more than that. Look for `MessageExecutionFailed`, not a reverted delivery.
3. **Trust two senders.** Change `HelloReceiver` so it accepts messages from a list of senders instead of one. Hint: a `mapping(bytes32 => mapping(address => bool))` keyed by chain and sender. You're done when you deploy a second `HelloSender`, trust both, send from each, and `received()` goes up for both.
4. **Find your message in the relayer.** Run `avalanche interchain relayer logs --local --last 50` and find the line that delivered `back online`.

## Next steps

- Do the same thing on Fuji with the [Interchain Messaging course](https://build.avax.network/academy/avalanche-l1/interchain-messaging) on Avalanche Academy. It deploys your own L1 on Fuji and uses a hosted relayer.
- Try the ICM tools in the [Builder Console](https://build.avax.network/console/icm/messenger): deploy a messenger and a relayer, and send a test message from the browser.
- Move tokens instead of strings with [Interchain Token Transfer](https://build.avax.network/docs/cross-chain/interchain-token-transfer/overview), which is built on the exact messages you sent today.
- Replace the hard-coded messenger address with `TeleporterRegistryApp` from the [ICM contracts](https://github.com/ava-labs/icm-services/tree/main/icm-contracts/avalanche/teleporter).

## Resources

- [What is ICM? (official docs)](https://build.avax.network/docs/cross-chain/avalanche-warp-messaging/overview)
- [ICM contracts overview](https://build.avax.network/docs/cross-chain/icm-contracts/overview)
- [ICM contract addresses](https://build.avax.network/docs/cross-chain/icm-contracts/addresses)
- [icm-services repository (contracts and relayer)](https://github.com/ava-labs/icm-services)
- [Interchain Messaging course, Avalanche Academy](https://build.avax.network/academy/avalanche-l1/interchain-messaging)
- [avalanche-cli repository](https://github.com/ava-labs/avalanche-cli)
- [Foundry book](https://book.getfoundry.sh)
- [Avalanche documentation](https://go.team1.network/docs)
