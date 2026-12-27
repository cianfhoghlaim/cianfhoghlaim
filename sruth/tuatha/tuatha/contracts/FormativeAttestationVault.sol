// SPDX-License-Identifier: BUSL-1.1
pragma solidity ^0.8.20;

/**
 * @title FormativeAttestationVault
 * @notice Non-financial, hashes-only Base L2 vault for Tuatha formative assessment attestations.
 * @dev Translates Havona's strongest defensive patterns (EIP-712 delegated gasless signing,
 *      auto-versioning, per-record canAccess ACL) while fixing every flaw flagged in Havona's
 *      SECURITY_ANALYSIS.md:
 *        - Role separation (admin / relayer / attester / guardian) instead of single owner
 *        - Replay protection (per-signer nonce + usedSignatures + expiry <= 1 hour)
 *        - Low-s ECDSA malleability protection (EIP-2) — no unchecked assembly recovery
 *        - Bounded revision cap (MAX_VERSIONS_PER_KEY = 50) & batch cap (MAX_BATCH_SIZE = 50)
 *        - Strictly paginated reads (zero unbounded loops)
 *        - Pause circuit-breaker & reentrancy lock
 *        - Zero student PII or raw responses on-chain; Evidence Ladder Gate G7 enforced
 */
contract FormativeAttestationVault {
    // ============ Roles ============
    bytes32 public constant DEFAULT_ADMIN_ROLE = 0x00;
    bytes32 public constant RELAYER_ROLE = keccak256("RELAYER_ROLE");
    bytes32 public constant ATTESTER_ROLE = keccak256("ATTESTER_ROLE");
    bytes32 public constant GUARDIAN_ROLE = keccak256("GUARDIAN_ROLE");

    mapping(bytes32 => mapping(address => bool)) public hasRole;

    // ============ EIP-712 Constants ============
    bytes32 private constant EIP712_DOMAIN_TYPEHASH = keccak256(
        "EIP712Domain(string name,string version,uint256 chainId,address verifyingContract)"
    );
    bytes32 public constant ATTESTATION_TYPEHASH = keccak256(
        "FormativeAttestation(bytes32 studentCommitment,bytes32 loKey,uint16 masteryBp,uint16 celticBonusBp,uint8 attesterKind,bytes32 evidenceHash,bytes32 provenanceSha256,bytes8 languageCode,uint256 nonce,uint256 expiry)"
    );
    // secp256k1 half curve order (EIP-2 low-s malleability protection)
    uint256 private constant SECP256K1_HALF_ORDER =
        0x7FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF5D576E7357A4501DDFE92F46681B20A0;

    bytes32 public immutable DOMAIN_SEPARATOR;

    // ============ Caps ============
    uint256 public constant MAX_VERSIONS_PER_KEY = 50;
    uint256 public constant MAX_BATCH_SIZE = 50;
    uint256 public constant MAX_EXPIRY_WINDOW = 1 hours;

    // ============ State ============
    bool public paused;
    uint256 private _lock;

    struct AttestationRecord {
        bytes32 evidenceHash;
        bytes32 provenanceSha256;
        uint16 masteryBp;
        uint16 celticBonusBp;
        uint8 attesterKind; // 0 = AI_AGENT, 1 = TEACHER_ORACLE, 2 = PEER_TUTOR
        bytes8 languageCode;
        uint64 timestamp;
        address attester;
    }

    /// @notice recordKey = keccak256(abi.encodePacked(studentCommitment, loKey))
    mapping(bytes32 => uint256) public versionCount;
    mapping(bytes32 => mapping(uint256 => AttestationRecord)) private _history;

    /// @notice Per-signer nonces & used signature digests (replay protection)
    mapping(address => uint256) public nonces;
    mapping(bytes32 => bool) public usedSignatures;

    /// @notice Time-bounded selective disclosure ACL: recordKey => verifier => expiresAt (0 = revoked/none)
    mapping(bytes32 => mapping(address => uint64)) public accessExpiresAt;

    // ============ Events ============
    event RoleUpdated(bytes32 indexed role, address indexed account, bool granted);
    event Paused(address indexed actor, bool isPaused);
    event AttemptVersioned(
        bytes32 indexed recordKey,
        uint256 indexed version,
        bytes32 oldEvidenceHash,
        bytes32 newEvidenceHash,
        uint16 masteryBp,
        uint16 celticBonusBp,
        uint8 attesterKind,
        bytes8 languageCode,
        bytes32 provenanceSha256,
        uint64 timestamp
    );
    event AccessGranted(bytes32 indexed recordKey, address indexed verifier, uint64 expiresAt);
    event AccessRevoked(bytes32 indexed recordKey, address indexed verifier);

    // ============ Modifiers ============
    modifier onlyRole(bytes32 role) {
        require(hasRole[role][msg.sender], "FormativeAttestationVault: missing role");
        _;
    }

    modifier whenNotPaused() {
        require(!paused, "FormativeAttestationVault: paused");
        _;
    }

    modifier nonReentrant() {
        require(_lock == 0, "FormativeAttestationVault: reentrant call");
        _lock = 1;
        _;
        _lock = 0;
    }

    constructor(address admin, address initialRelayer, address initialAttester) {
        require(admin != address(0), "admin is zero");
        hasRole[DEFAULT_ADMIN_ROLE][admin] = true;
        emit RoleUpdated(DEFAULT_ADMIN_ROLE, admin, true);
        if (initialRelayer != address(0)) {
            hasRole[RELAYER_ROLE][initialRelayer] = true;
            emit RoleUpdated(RELAYER_ROLE, initialRelayer, true);
        }
        if (initialAttester != address(0)) {
            hasRole[ATTESTER_ROLE][initialAttester] = true;
            emit RoleUpdated(ATTESTER_ROLE, initialAttester, true);
        }
        DOMAIN_SEPARATOR = keccak256(
            abi.encode(
                EIP712_DOMAIN_TYPEHASH,
                keccak256(bytes("FormativeAttestationVault")),
                keccak256(bytes("1")),
                block.chainid,
                address(this)
            )
        );
    }

    // ============ Admin Controls ============
    function setRole(bytes32 role, address account, bool granted) external onlyRole(DEFAULT_ADMIN_ROLE) {
        require(account != address(0), "account is zero");
        hasRole[role][account] = granted;
        emit RoleUpdated(role, account, granted);
    }

    function setPaused(bool isPaused) external onlyRole(DEFAULT_ADMIN_ROLE) {
        paused = isPaused;
        emit Paused(msg.sender, isPaused);
    }

    // ============ EIP-712 Gasless Delegated Submission ============
    function submitSignedAttestation(
        bytes32 studentCommitment,
        bytes32 loKey,
        uint16 masteryBp,
        uint16 celticBonusBp,
        uint8 attesterKind,
        bytes32 evidenceHash,
        bytes32 provenanceSha256,
        bytes8 languageCode,
        uint256 expiry,
        address attester,
        uint8 v,
        bytes32 r,
        bytes32 s
    ) external onlyRole(RELAYER_ROLE) whenNotPaused nonReentrant returns (uint256 newVersion) {
        require(hasRole[ATTESTER_ROLE][attester], "signer lacks ATTESTER_ROLE");
        // Evidence Ladder Gate G7
        require(provenanceSha256 != bytes32(0), "G7: provenance required");
        require(evidenceHash != bytes32(0), "evidenceHash required");
        require(masteryBp <= 10_000, "masteryBp > 10000");
        require(celticBonusBp == 10_000 || celticBonusBp == 15_000, "invalid celticBonusBp");
        require(attesterKind <= 2, "invalid attesterKind");
        require(block.timestamp <= expiry, "signature expired");
        require(expiry <= block.timestamp + MAX_EXPIRY_WINDOW, "expiry too far");
        require(uint256(s) <= SECP256K1_HALF_ORDER, "malleable signature s");
        require(v == 27 || v == 28, "invalid signature v");

        uint256 signerNonce = nonces[attester];
        bytes32 structHash = keccak256(
            abi.encode(
                ATTESTATION_TYPEHASH,
                studentCommitment,
                loKey,
                masteryBp,
                celticBonusBp,
                attesterKind,
                evidenceHash,
                provenanceSha256,
                languageCode,
                signerNonce,
                expiry
            )
        );
        bytes32 digest = keccak256(abi.encodePacked("\x19\x01", DOMAIN_SEPARATOR, structHash));
        address recovered = ecrecover(digest, v, r, s);
        require(recovered != address(0) && recovered == attester, "invalid EIP-712 signature");

        bytes32 sigDigest = keccak256(abi.encodePacked(v, r, s));
        require(!usedSignatures[sigDigest], "signature replay");
        usedSignatures[sigDigest] = true;
        nonces[attester] = signerNonce + 1;

        bytes32 recordKey = keccak256(abi.encodePacked(studentCommitment, loKey));
        uint256 prevCount = versionCount[recordKey];
        require(prevCount < MAX_VERSIONS_PER_KEY, "MAX_VERSIONS_PER_KEY reached");

        bytes32 oldHash = prevCount == 0 ? bytes32(0) : _history[recordKey][prevCount].evidenceHash;
        newVersion = prevCount + 1;
        versionCount[recordKey] = newVersion;

        _history[recordKey][newVersion] = AttestationRecord({
            evidenceHash: evidenceHash,
            provenanceSha256: provenanceSha256,
            masteryBp: masteryBp,
            celticBonusBp: celticBonusBp,
            attesterKind: attesterKind,
            languageCode: languageCode,
            timestamp: uint64(block.timestamp),
            attester: attester
        });

        emit AttemptVersioned(
            recordKey,
            newVersion,
            oldHash,
            evidenceHash,
            masteryBp,
            celticBonusBp,
            attesterKind,
            languageCode,
            provenanceSha256,
            uint64(block.timestamp)
        );
    }

    // ============ Time-Bounded Selective Disclosure ACL ============
    function grantAccess(
        bytes32 recordKey,
        address verifier,
        uint64 expiresAt
    ) external whenNotPaused {
        require(
            hasRole[GUARDIAN_ROLE][msg.sender] || hasRole[DEFAULT_ADMIN_ROLE][msg.sender],
            "not authorized to grant"
        );
        require(verifier != address(0), "verifier is zero");
        require(expiresAt > block.timestamp, "expiresAt must be in future");
        accessExpiresAt[recordKey][verifier] = expiresAt;
        emit AccessGranted(recordKey, verifier, expiresAt);
    }

    function grantAccessBatch(
        bytes32[] calldata recordKeys,
        address[] calldata verifiers,
        uint64[] calldata expiries
    ) external whenNotPaused {
        require(
            hasRole[GUARDIAN_ROLE][msg.sender] || hasRole[DEFAULT_ADMIN_ROLE][msg.sender],
            "not authorized to grant"
        );
        uint256 len = recordKeys.length;
        require(len == verifiers.length && len == expiries.length, "length mismatch");
        require(len <= MAX_BATCH_SIZE, "batch exceeds MAX_BATCH_SIZE");
        for (uint256 i = 0; i < len; i++) {
            require(verifiers[i] != address(0), "verifier is zero");
            require(expiries[i] > block.timestamp, "expiresAt must be in future");
            accessExpiresAt[recordKeys[i]][verifiers[i]] = expiries[i];
            emit AccessGranted(recordKeys[i], verifiers[i], expiries[i]);
        }
    }

    function revokeAccess(bytes32 recordKey, address verifier) external {
        require(
            hasRole[GUARDIAN_ROLE][msg.sender] || hasRole[DEFAULT_ADMIN_ROLE][msg.sender],
            "not authorized to revoke"
        );
        accessExpiresAt[recordKey][verifier] = 0;
        emit AccessRevoked(recordKey, verifier);
    }

    function hasActiveAccess(bytes32 recordKey, address account) public view returns (bool) {
        if (hasRole[ATTESTER_ROLE][account] || hasRole[DEFAULT_ADMIN_ROLE][account]) {
            return true;
        }
        return accessExpiresAt[recordKey][account] > block.timestamp;
    }

    // ============ Paginated History Reads (No Unbounded Loops) ============
    function getAttestationHistory(
        bytes32 recordKey,
        uint256 offset,
        uint256 limit
    ) external view returns (AttestationRecord[] memory items, uint256 total) {
        require(hasActiveAccess(recordKey, msg.sender), "access denied");
        require(limit > 0 && limit <= MAX_VERSIONS_PER_KEY, "invalid limit");
        total = versionCount[recordKey];
        if (offset >= total) {
            return (new AttestationRecord[](0), total);
        }
        uint256 end = offset + limit;
        if (end > total) {
            end = total;
        }
        uint256 count = end - offset;
        items = new AttestationRecord[](count);
        for (uint256 i = 0; i < count; i++) {
            items[i] = _history[recordKey][offset + i + 1]; // 1-indexed versions
        }
    }
}
