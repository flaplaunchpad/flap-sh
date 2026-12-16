// SPDX-License-Identifier: MIT
pragma solidity ^0.8.26;

import {Test} from "forge-std/Test.sol";
import {DailyKeeper} from "../solidity/DailyKeeper.sol";
import {FlapAddresses} from "@flap-addresses/FlapAddresses.sol";

/// @dev Minimal stand-in for the Trigger Service, etched at its BNB Chain address.
contract MockTriggerService {
    uint256 public constant FEE = 0.0002 ether;
    uint256 public nextId = 1;
    mapping(uint256 => address) public requester;
    mapping(uint256 => uint64) public executeAfterOf;

    function getFee() external pure returns (uint256) {
        return FEE;
    }

    function requestTrigger(uint64 executeAfter) external payable returns (uint256 id) {
        require(msg.value >= FEE, "fee");
        id = nextId++;
        requester[id] = msg.sender;
        executeAfterOf[id] = executeAfter;
    }

    function fire(uint256 id) external {
        require(block.timestamp >= executeAfterOf[id], "too early");
        DailyKeeper(payable(requester[id])).trigger(id);
    }
}

contract DailyKeeperTest is Test {
    DailyKeeper keeper;
    MockTriggerService svc;

    function setUp() public {
        vm.chainId(56);
        address at = FlapAddresses.infraTriggerService();
        vm.etch(at, address(new MockTriggerService()).code);
        svc = MockTriggerService(at);
        vm.store(at, bytes32(uint256(0)), bytes32(uint256(1))); // nextId = 1 (constructor storage is not etched)
        keeper = new DailyKeeper();
        vm.deal(address(keeper), 1 ether);
    }

    function test_resolvesTriggerServiceForChain() public view {
        assertEq(address(keeper.triggerService()), 0xcf4EE25035CF883895110f367F5BA8172416a7F9);
    }

    function test_runsDailyAndReschedules() public {
        keeper.start();
        uint256 first = keeper.pendingRequest();
        assertEq(first, 1);

        vm.expectRevert("too early");
        svc.fire(first);

        vm.warp(block.timestamp + 1 days);
        svc.fire(first);
        assertEq(keeper.runs(), 1);
        assertEq(keeper.pendingRequest(), 2, "next run scheduled");

        vm.warp(block.timestamp + 1 days);
        svc.fire(2);
        assertEq(keeper.runs(), 2);
    }

    function test_onlyTriggerServiceCanCall() public {
        keeper.start();
        vm.expectRevert(DailyKeeper.OnlyTriggerService.selector);
        keeper.trigger(1);
    }

    function test_cannotStartTwice() public {
        keeper.start();
        vm.expectRevert(abi.encodeWithSelector(DailyKeeper.AlreadyScheduled.selector, 1));
        keeper.start();
    }

    function test_revertsOnUnsupportedChain() public {
        vm.chainId(1);
        vm.expectRevert();
        new DailyKeeper();
    }
}
