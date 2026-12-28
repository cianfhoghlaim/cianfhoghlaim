# Tasks: CIANCHOSAINT OpenMined Federated Datasites (`IE` · `NI` · `EN`)

- [x] Draft and strictly validate OpenSpec change proposal `2026-12-27-cianchosaint-openmined-federated-datasite-v1`.
- [x] Implement `sruth/cianchosaint/meaisinfhoghlaim/datasite/` (`policy.py`, `crypto_channel.py`, `twin.py`, `rds_governance.py`, `node.py`, `event_rpc.py`, `__init__.py`, `README.md`).
- [x] Implement `sruth/cianchosaint/meaisinfhoghlaim/federated/` (`privacy.py`, `fedrag.py`, `fl_coordinator.py`, `__init__.py`, `README.md`).
- [x] Upgrade `collaboration_workspace.py` (thread-safe default manager singleton, new canonical hosts, Datasite/Twin/RDS methods).
- [x] Upgrade `cross_jurisdiction_query.py` to execute live clearance-gated `CrossAgencyFedRAGCoordinator` queries while preserving backward-compatible schema.
- [x] Add `federated_datasite_tools.py`, export in `tools/__init__.py`, and wire into `{ga,psni,met,intel,mod,idf}_root_agent.py`.
- [x] Add BAML schema `baml_src/sruth/cianchosaint/processing/federated_datasite_governance.baml`.
- [x] Add comprehensive pytest suites (`tests/datasite/` and `tests/federated/`) and verify all relevant Cianchosaint test suites pass.
- [x] Add tri-national case study `sruth/cianchosaint/docs/case-study/tri-national-openmined-federated-datasite.md` and update `sruth/cianchosaint/README.md`.
