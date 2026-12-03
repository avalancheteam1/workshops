// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {ITeleporterReceiver} from "./ITeleporter.sol";

// Lives on your L1. Accepts messages from one sender contract on one chain, and stores the latest one.
contract HelloReceiver is ITeleporterReceiver {
    address public constant MESSENGER = 0x253b2784c75e510dD0fF1da844684a1aC0aa5fcf;

    bytes32 public immutable trustedSourceChain; // blockchain ID of the chain the sender lives on
    address public immutable trustedSender; // the HelloSender contract on that chain

    string public lastMessage;
    uint256 public received;

    constructor(bytes32 sourceChain, address sender) {
        // Catches an empty $C_ID or $SENDER at deploy time, instead of a receiver that trusts nobody.
        require(sourceChain != bytes32(0), "source chain is zero");
        require(sender != address(0), "sender is zero");
        trustedSourceChain = sourceChain;
        trustedSender = sender;
    }

    function receiveTeleporterMessage(bytes32 sourceBlockchainID, address originSenderAddress, bytes calldata message)
        external
    {
        // 1. Only the messenger delivers. Without this, anyone could call this function directly.
        require(msg.sender == MESSENGER, "only the messenger can deliver");
        // 2. The messenger delivers for everyone. Check who actually sent it, and from where.
        require(sourceBlockchainID == trustedSourceChain, "wrong source chain");
        require(originSenderAddress == trustedSender, "unknown sender");

        lastMessage = abi.decode(message, (string));
        received++;
    }
}
