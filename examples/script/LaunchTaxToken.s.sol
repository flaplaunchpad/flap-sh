// SPDX-License-Identifier: MIT
pragma solidity ^0.8.26;

import {Script, console2} from "forge-std/Script.sol";
import {IPortal, IPortalTypes, IPortalCommonTypes} from "@flap/IPortal.sol";
import {FlapAddresses} from "@flap-addresses/FlapAddresses.sol";

/// @notice Launch a Flap Tax Token V3 on the bonding curve (BNB Chain).
///
///   3% buy / 5% sell tax for one year; 40% of the tax to the deployer, 60% paid to holders as BNB dividends.
///
/// Prerequisites (see docs/bonding-curve/launch-tokens.md):
///   META_CID  metadata CID from https://funcs.flap.sh/api/upload
///   SALT      CREATE2 salt whose predicted token address ends in 7777
///             (deployer = Portal, implementation = TaxTokenV3Impl)
///   BUY_WEI   optional initial buy in wei (default 0)
///
///   forge script script/LaunchTaxToken.s.sol --rpc-url $BSC_RPC_URL --broadcast --account deployer
contract LaunchTaxToken is Script {
    function run() external returns (address token) {
        string memory meta = vm.envString("META_CID");
        bytes32 salt = vm.envBytes32("SALT");
        uint256 buyWei = vm.envOr("BUY_WEI", uint256(0));

        IPortal portal = IPortal(payable(FlapAddresses.bcPortal()));

        IPortalTypes.NewTokenV6Params memory p;
        p.name = vm.envOr("NAME", string("Example"));
        p.symbol = vm.envOr("SYMBOL", string("EXMPL"));
        p.meta = meta;
        p.dexThresh = IPortalCommonTypes.DexThreshType.FOUR_FIFTHS; // migrate at 80% sold
        p.salt = salt;
        p.migratorType = IPortalTypes.MigratorType.V2_MIGRATOR; // tax tokens always migrate to V2
        p.quoteToken = address(0); // native BNB
        p.quoteAmt = buyWei;
        p.beneficiary = msg.sender; // receives the mktBps share
        p.permitData = "";
        p.extensionID = bytes32(0);
        p.extensionData = "";
        p.dexId = IPortalTypes.DEXId.DEX0; // PancakeSwap on BNB Chain
        p.lpFeeProfile = IPortalTypes.V3LPFeeProfile.LP_FEE_PROFILE_STANDARD;
        p.buyTaxRate = 300; // 3%
        p.sellTaxRate = 500; // 5%
        p.taxDuration = 365 days;
        p.antiFarmerDuration = 1 days;
        p.mktBps = 4_000;
        p.deflationBps = 0;
        p.dividendBps = 6_000;
        p.lpBps = 0;
        p.minimumShareBalance = 10_000 ether; // ≥ 10,000 tokens to earn dividends
        p.dividendToken = address(0); // BNB dividends (must match the native quote)
        p.commissionReceiver = address(0);
        p.tokenVersion = IPortalTypes.TokenVersion.TOKEN_TAXED_V3;

        vm.startBroadcast();
        token = portal.newTokenV6{value: buyWei}(p);
        vm.stopBroadcast();

        console2.log("token", token);
        console2.log("page  https://flap.sh/bnb/", token);
    }
}
