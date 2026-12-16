// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {ITeleporterMessenger, TeleporterFeeInfo, TeleporterMessageInput} from "./ITeleporter.sol";

// Lives on the C-Chain. Hands a string to the ICM messenger, addressed to a contract on another chain.
contract HelloSender {
    ITeleporterMessenger public constant MESSENGER = ITeleporterMessenger(0x253b2784c75e510dD0fF1da844684a1aC0aa5fcf);

    function sendHello(bytes32 destinationBlockchainID, address receiver, string calldata text)
        external
        returns (bytes32 messageID)
    {
        messageID = MESSENGER.sendCrossChainMessage(
            TeleporterMessageInput({
                destinationBlockchainID: destinationBlockchainID,
                destinationAddress: receiver,
                feeInfo: TeleporterFeeInfo({feeTokenAddress: address(0), amount: 0}), // our own relayer, no tip
                requiredGasLimit: 200_000, // enough for the receiver to store one short string
                allowedRelayerAddresses: new address[](0),
                message: abi.encode(text)
            })
        );
    }
}
