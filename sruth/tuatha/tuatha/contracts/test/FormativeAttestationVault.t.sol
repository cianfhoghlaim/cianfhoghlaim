// SPDX-License-Identifier: BUSL-1.1
pragma solidity ^0.8.20;

import "../FormativeAttestationVault.sol";
import "../CurriculumRegistry.sol";

interface Vm {
    function warp(uint256) external;
    function prank(address) external;
    function addr(uint256) external returns (address);
    function sign(uint256, bytes32) external returns (uint8, bytes32, bytes32);
    function expectRevert(bytes calldata) external;
}

contract FormativeAttestationVaultTest {
    Vm constant vm = Vm(address(uint160(uint256(keccak256("hevm cheat code")))));

    uint256 internal constant ATTESTER_PK = 0xA11CE;
    address internal attester;
    address internal admin = address(0x1001);
    address internal relayer = address(0x1002);
    address internal guardian = address(0x1003);
    address internal verifier = address(0x1004);

    FormativeAttestationVault internal vault;
    CurriculumRegistry internal registry;

    function setUp() public {
        attester = vm.addr(ATTESTER_PK);
        vault = new FormativeAttestationVault(admin, relayer, attester);
        vm.prank(admin);
        vault.setRole(vault.GUARDIAN_ROLE(), guardian, true);
        registry = new CurriculumRegistry(admin);
    }

    function _digest(
        bytes32 studentCommitment,
        bytes32 loKey,
        uint16 masteryBp,
        uint16 celticBonusBp,
        uint8 attesterKind,
        bytes32 evidenceHash,
        bytes32 provenanceSha256,
        bytes8 languageCode,
        uint256 nonce,
        uint256 expiry
    ) internal view returns (bytes32) {
        bytes32 structHash = keccak256(
            abi.encode(
                vault.ATTESTATION_TYPEHASH(),
                studentCommitment,
                loKey,
                masteryBp,
                celticBonusBp,
                attesterKind,
                evidenceHash,
                provenanceSha256,
                languageCode,
                nonce,
                expiry
            )
        );
        return keccak256(abi.encodePacked("\x19\x01", vault.DOMAIN_SEPARATOR(), structHash));
    }

    function testSubmitAndVersionAndAcl() public {
        vm.warp(1_766_800_000);
        bytes32 sc = keccak256("student-ctx-1");
        bytes32 lo = keccak256("LC-MATHS-LO-2.4");
        bytes32 ev1 = keccak256("ev1");
        bytes32 prov = keccak256("official-ncca-pdf");
        uint256 exp = block.timestamp + 900;

        bytes32 d1 = _digest(sc, lo, 7500, 15000, 1, ev1, prov, bytes8("ga"), 0, exp);
        (uint8 v, bytes32 r, bytes32 s) = vm.sign(ATTESTER_PK, d1);

        vm.prank(relayer);
        uint256 ver = vault.submitSignedAttestation(
            sc, lo, 7500, 15000, 1, ev1, prov, bytes8("ga"), exp, attester, v, r, s
        );
        assert(ver == 1);

        bytes32 recordKey = keccak256(abi.encodePacked(sc, lo));
        vm.prank(guardian);
        vault.grantAccess(recordKey, verifier, uint64(block.timestamp + 3600));

        vm.prank(verifier);
        (FormativeAttestationVault.AttestationRecord[] memory items, uint256 total) =
            vault.getAttestationHistory(recordKey, 0, 10);
        assert(total == 1);
        assert(items[0].celticBonusBp == 15000);
        assert(items[0].attesterKind == 1);

        // Revoke immediately blocks verifier
        vm.prank(guardian);
        vault.revokeAccess(recordKey, verifier);
        vm.prank(verifier);
        vm.expectRevert(bytes("access denied"));
        vault.getAttestationHistory(recordKey, 0, 10);
    }

    function testRejectsEmptyProvenanceG7() public {
        vm.warp(1_766_800_000);
        bytes32 sc = keccak256("student-ctx-2");
        bytes32 lo = keccak256("LC-GA-LO-1.1");
        bytes32 ev1 = keccak256("ev-no-prov");
        uint256 exp = block.timestamp + 600;
        bytes32 d1 = _digest(sc, lo, 8000, 15000, 0, ev1, bytes32(0), bytes8("ga"), 0, exp);
        (uint8 v, bytes32 r, bytes32 s) = vm.sign(ATTESTER_PK, d1);

        vm.prank(relayer);
        vm.expectRevert(bytes("G7: provenance required"));
        vault.submitSignedAttestation(
            sc, lo, 8000, 15000, 0, ev1, bytes32(0), bytes8("ga"), exp, attester, v, r, s
        );
    }
}
