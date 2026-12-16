// SPDX-License-Identifier: MIT
pragma solidity ^0.8.26;

import {IFlapTriggerService, ITriggerReceiver} from "@flap/IFlapTriggerService.sol";
import {FlapAddresses} from "@flap-addresses/FlapAddresses.sol";

/// @title DailyKeeper
/// @notice Runs `_work()` roughly once a day using the Flap Trigger Service, with no off-chain keeper.
/// @dev Fund the contract with BNB to pay the trigger fee (0.0002 BNB per run on BNB Chain; read via getFee()).
///      Each callback re-schedules the next one. `executeAfter` is a lower bound, not an exact time.
contract DailyKeeper is ITriggerReceiver {
    IFlapTriggerService public immutable triggerService;
    uint64 public constant INTERVAL = 1 days;

    /// @dev requestId of the currently scheduled run (0 = none).
    uint256 public pendingRequest;
    uint256 public runs;

    event Scheduled(uint256 indexed requestId, uint64 executeAfter);
    event Worked(uint256 indexed requestId, uint256 runs);

    error OnlyTriggerService();
    error UnknownRequest(uint256 requestId);
    error AlreadyScheduled(uint256 requestId);

    constructor() {
        // Resolves the Trigger Service for block.chainid; reverts on chains where it is not deployed.
        triggerService = IFlapTriggerService(FlapAddresses.infraTriggerService());
    }

    receive() external payable {}

    /// @notice Kick off the loop. Anyone can call it while nothing is scheduled.
    function start() external {
        if (pendingRequest != 0) revert AlreadyScheduled(pendingRequest);
        _schedule();
    }

    /// @inheritdoc ITriggerReceiver
    function trigger(uint256 requestId) external {
        if (msg.sender != address(triggerService)) revert OnlyTriggerService();
        if (requestId != pendingRequest) revert UnknownRequest(requestId);
        pendingRequest = 0; // clear before doing anything else

        _work();
        emit Worked(requestId, ++runs);

        if (address(this).balance >= triggerService.getFee()) _schedule();
    }

    function _schedule() internal {
        uint64 executeAfter = uint64(block.timestamp) + INTERVAL;
        uint256 id = triggerService.requestTrigger{value: triggerService.getFee()}(executeAfter);
        pendingRequest = id;
        emit Scheduled(id, executeAfter);
    }

    /// @dev Put the periodic action here (buyback, reward epoch, …). Keep it under getMaxCallbackGas().
    function _work() internal virtual {}
}
