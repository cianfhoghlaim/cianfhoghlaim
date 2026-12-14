// SPDX-License-Identifier: BUSL-1.1
pragma solidity ^0.8.20;

import {Test, console2} from "forge-std/Test.sol";
import {AchievementToken} from "../AchievementToken.sol";
import {RevocationList} from "../RevocationList.sol";

/**
 * @title AchievementTokenTest
 * @notice Foundry tests for the Soulbound AchievementToken contract.
 * @dev Verifies:
 *      1. `mint()` succeeds for authorized minter and updates balance/supply/audit maps.
 *      2. `mint()` reverts for non-minter, zero student, zero evidenceHash, and duplicate evidenceHash (replay protection).
 *      3. `transfer()`, `transferFrom()`, and `approve()` unconditionally revert (soulbound invariant).
 *      4. `allowance()` always returns 0.
 *      5. Owner-gated rotation (`rotateMinter`, `rotateOwner`, `setRevocationList`) and `_isRevoked()` integration.
 *
 *      Run with:
 *        forge test --match-contract AchievementTokenTest
 */
contract AchievementTokenTest is Test {
    AchievementToken public token;
    RevocationList public revocationList;

    address public owner = address(this);
    address public minter = address(0xA11CE);
    address public student = address(0xB0B);
    address public recipient = address(0xCAFE);
    address public attacker = address(0xDEAD);

    bytes internal constant SOULBOUND_REVERT =
        bytes("AchievementToken: non-transferable - this is an educational achievement record, not a tradeable asset");

    event AchievementMinted(
        address indexed student,
        uint256 amount,
        bytes32 indexed evidenceHash
    );
    event OwnerRotated(address indexed previousOwner, address indexed newOwner);
    event MinterRotated(address indexed previousMinter, address indexed newMinter);
    event RevocationListSet(address indexed previousList, address indexed newList);

    function setUp() public {
        revocationList = new RevocationList();
        token = new AchievementToken(minter, address(revocationList));
        assertEq(token.owner(), owner);
        assertEq(token.minter(), minter);
        assertEq(token.revocationList(), address(revocationList));
    }

    // ========================================================================
    // Metadata & Constructor
    // ========================================================================

    function test_metadata_constants() public view {
        assertEq(token.name(), "Cianfhoghlaim Achievement Token");
        assertEq(token.symbol(), "ACHV");
        assertEq(token.decimals(), 0);
        assertEq(token.MAX_SUPPLY(), 100_000_000);
        assertEq(token.MINT_AMOUNT_PER_BADGE(), 10);
        assertEq(token.totalSupply(), 0);
    }

    function test_constructor_rejects_zero_minter() public {
        vm.expectRevert(bytes("AchievementToken: minter is zero address"));
        new AchievementToken(address(0), address(0));
    }

    // ========================================================================
    // Minting & Replay Protection
    // ========================================================================

    function test_mint_by_minter_succeeds() public {
        bytes32 evidenceHash = keccak256("lc-maths-hl-2026-quest-01");

        vm.expectEmit(true, true, false, true);
        emit AchievementMinted(student, token.MINT_AMOUNT_PER_BADGE(), evidenceHash);

        vm.prank(minter);
        token.mint(student, evidenceHash);

        assertEq(token.totalSupply(), 10);
        assertEq(token.balanceOf(student), 10);
        assertEq(token.balanceOfRaw(student), 10);
        assertTrue(token.mintedForEvidence(evidenceHash));
        assertEq(token.mintedAmountForEvidence(evidenceHash), 10);
    }

    function test_mint_reverts_on_duplicate_evidence_hash_replay() public {
        bytes32 evidenceHash = keccak256("lc-gaeilge-hl-2026-quest-02");

        vm.startPrank(minter);
        token.mint(student, evidenceHash);

        vm.expectRevert(bytes("AchievementToken: already minted for this evidence"));
        token.mint(student, evidenceHash);

        // Even for a different student, the same evidenceHash cannot replay-mint.
        vm.expectRevert(bytes("AchievementToken: already minted for this evidence"));
        token.mint(recipient, evidenceHash);
        vm.stopPrank();
    }

    function test_mint_reverts_for_non_minter() public {
        bytes32 evidenceHash = keccak256("unauthorized-mint-attempt");

        vm.prank(attacker);
        vm.expectRevert(bytes("AchievementToken: caller is not the minter"));
        token.mint(student, evidenceHash);
    }

    function test_mint_reverts_for_zero_student() public {
        bytes32 evidenceHash = keccak256("zero-student-attempt");

        vm.prank(minter);
        vm.expectRevert(bytes("AchievementToken: student is zero address"));
        token.mint(address(0), evidenceHash);
    }

    function test_mint_reverts_for_zero_evidence_hash() public {
        vm.prank(minter);
        vm.expectRevert(bytes("AchievementToken: evidenceHash required"));
        token.mint(student, bytes32(0));
    }

    // ========================================================================
    // Soulbound Invariants (Unconditional Reverts on Transfer / Approve)
    // ========================================================================

    function test_transfer_unconditionally_reverts() public {
        bytes32 evidenceHash = keccak256("soulbound-transfer-test");
        vm.prank(minter);
        token.mint(student, evidenceHash);

        vm.prank(student);
        vm.expectRevert(SOULBOUND_REVERT);
        token.transfer(recipient, 10);

        // Even zero-value transfers revert unconditionally.
        vm.prank(student);
        vm.expectRevert(SOULBOUND_REVERT);
        token.transfer(recipient, 0);
    }

    function test_transferFrom_unconditionally_reverts() public {
        bytes32 evidenceHash = keccak256("soulbound-transferFrom-test");
        vm.prank(minter);
        token.mint(student, evidenceHash);

        vm.prank(recipient);
        vm.expectRevert(SOULBOUND_REVERT);
        token.transferFrom(student, recipient, 10);
    }

    function test_approve_unconditionally_reverts_and_allowance_is_zero() public {
        assertEq(token.allowance(student, recipient), 0);

        vm.prank(student);
        vm.expectRevert(SOULBOUND_REVERT);
        token.approve(recipient, 10);

        assertEq(token.allowance(student, recipient), 0);
    }

    // ========================================================================
    // RevocationList Integration & Key Rotation
    // ========================================================================

    function test_isRevoked_reads_revocation_list() public {
        bytes32 evidenceHash = keccak256("revocable-badge-01");
        vm.prank(minter);
        token.mint(student, evidenceHash);

        assertFalse(token._isRevoked(evidenceHash));
        revocationList.revoke(evidenceHash, "academic_misconduct");
        assertTrue(token._isRevoked(evidenceHash));
        assertEq(token.effectiveBalanceOf(student), 0);
    }

    function test_rotate_minter_and_owner() public {
        address newMinter = address(0x1234);
        address newOwner = address(0x5678);

        vm.expectEmit(true, true, false, false);
        emit MinterRotated(minter, newMinter);
        token.rotateMinter(newMinter);
        assertEq(token.minter(), newMinter);

        vm.expectEmit(true, true, false, false);
        emit OwnerRotated(owner, newOwner);
        token.rotateOwner(newOwner);
        assertEq(token.owner(), newOwner);

        // Previous owner can no longer rotate minter.
        vm.expectRevert(bytes("AchievementToken: caller is not the owner"));
        token.rotateMinter(minter);
    }

    function test_setRevocationList_can_unset() public {
        vm.expectEmit(true, true, false, false);
        emit RevocationListSet(address(revocationList), address(0));
        token.setRevocationList(address(0));
        assertEq(token.revocationList(), address(0));
        assertFalse(token._isRevoked(keccak256("any-hash")));
    }
}
