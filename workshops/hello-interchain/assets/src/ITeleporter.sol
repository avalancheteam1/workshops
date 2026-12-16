// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

// The two pieces of the ICM interface this workshop uses, and nothing else.
// The ABI matches TeleporterMessenger v1.0.0, which sits at
// 0x253b2784c75e510dD0fF1da844684a1aC0aa5fcf on every chain that has ICM.
// Full interface: https://github.com/ava-labs/icm-services/tree/main/icm-contracts/avalanche/teleporter

struct TeleporterFeeInfo {
    address feeTokenAddress;
    uint256 amount;
}

struct TeleporterMessageInput {
    bytes32 destinationBlockchainID; // the P-Chain ID of the destination chain, not its EVM chain ID
    address destinationAddress; // the contract that receives the message
    TeleporterFeeInfo feeInfo; // a tip for the relayer; zero is allowed
    uint256 requiredGasLimit; // gas the receiver gets on the destination chain
    address[] allowedRelayerAddresses; // empty = any relayer may deliver
    bytes message; // your payload, any bytes
}

interface ITeleporterMessenger {
    function sendCrossChainMessage(TeleporterMessageInput calldata messageInput) external returns (bytes32 messageID);
}

interface ITeleporterReceiver {
    function receiveTeleporterMessage(bytes32 sourceBlockchainID, address originSenderAddress, bytes calldata message)
        external;
}
