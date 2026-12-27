// SPDX-License-Identifier: BUSL-1.1
pragma solidity ^0.8.20;

/**
 * @title CurriculumRegistry
 * @notice 3-tier flattened curriculum hierarchy (Jurisdiction -> Subject/Chamber -> LearningOutcome)
 *         following Cianchosaint's flattened attribute-hash hierarchy pattern.
 * @dev Stores only minimal existence links and bytes32 attribute hashes (e.g. syllabus_sha256,
 *      rubric_hash, celtic_multiplier_bp, licenseHash for IDSov / Tuath Community License).
 */
contract CurriculumRegistry {
    address public admin;
    uint256 public constant MAX_BATCH_SIZE = 50;

    uint256 private _nextJurisdictionId = 1;
    uint256 private _nextSubjectId = 1;
    uint256 private _nextOutcomeId = 1;

    struct Jurisdiction {
        bool exists;
        bytes32 licenseHash; // IDSov / Tuath Community License digest
    }
    struct Subject {
        bool exists;
        uint256 jurisdictionId;
    }
    struct LearningOutcome {
        bool exists;
        uint256 subjectId;
    }

    mapping(uint256 => Jurisdiction) public jurisdictions;
    mapping(uint256 => Subject) public subjects;
    mapping(uint256 => LearningOutcome) public outcomes;

    mapping(uint256 => mapping(bytes32 => bytes32)) public jurisdictionAttributes;
    mapping(uint256 => mapping(bytes32 => bytes32)) public subjectAttributes;
    mapping(uint256 => mapping(bytes32 => bytes32)) public outcomeAttributes;

    event JurisdictionCreated(uint256 indexed id, bytes32 licenseHash);
    event SubjectCreated(uint256 indexed id, uint256 indexed jurisdictionId);
    event OutcomeCreated(uint256 indexed id, uint256 indexed subjectId);
    event OutcomeAttributeSet(uint256 indexed id, bytes32 indexed key, bytes32 value);
    event AdminRotated(address indexed previousAdmin, address indexed newAdmin);

    modifier onlyAdmin() {
        require(msg.sender == admin, "CurriculumRegistry: not admin");
        _;
    }

    constructor(address initialAdmin) {
        require(initialAdmin != address(0), "admin is zero");
        admin = initialAdmin;
    }

    function rotateAdmin(address newAdmin) external onlyAdmin {
        require(newAdmin != address(0), "newAdmin is zero");
        emit AdminRotated(admin, newAdmin);
        admin = newAdmin;
    }

    function createJurisdiction(bytes32 licenseHash) external onlyAdmin returns (uint256 id) {
        id = _nextJurisdictionId++;
        jurisdictions[id] = Jurisdiction({exists: true, licenseHash: licenseHash});
        emit JurisdictionCreated(id, licenseHash);
    }

    function createSubject(uint256 jurisdictionId) external onlyAdmin returns (uint256 id) {
        require(jurisdictions[jurisdictionId].exists, "jurisdiction not found");
        id = _nextSubjectId++;
        subjects[id] = Subject({exists: true, jurisdictionId: jurisdictionId});
        emit SubjectCreated(id, jurisdictionId);
    }

    function createOutcome(
        uint256 subjectId,
        bytes32[] calldata keys,
        bytes32[] calldata values
    ) external onlyAdmin returns (uint256 id) {
        require(subjects[subjectId].exists, "subject not found");
        require(keys.length == values.length, "length mismatch");
        require(keys.length <= MAX_BATCH_SIZE, "batch exceeds MAX_BATCH_SIZE");
        id = _nextOutcomeId++;
        outcomes[id] = LearningOutcome({exists: true, subjectId: subjectId});
        emit OutcomeCreated(id, subjectId);
        for (uint256 i = 0; i < keys.length; i++) {
            outcomeAttributes[id][keys[i]] = values[i];
            emit OutcomeAttributeSet(id, keys[i], values[i]);
        }
    }

    function setOutcomeAttributes(
        uint256 outcomeId,
        bytes32[] calldata keys,
        bytes32[] calldata values
    ) external onlyAdmin {
        require(outcomes[outcomeId].exists, "outcome not found");
        require(keys.length == values.length, "length mismatch");
        require(keys.length <= MAX_BATCH_SIZE, "batch exceeds MAX_BATCH_SIZE");
        for (uint256 i = 0; i < keys.length; i++) {
            outcomeAttributes[outcomeId][keys[i]] = values[i];
            emit OutcomeAttributeSet(outcomeId, keys[i], values[i]);
        }
    }
}
