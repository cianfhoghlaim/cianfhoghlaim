"""Unit tests for general raw external hard drive source & gdrive_rclone destination."""
from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from dlt_sources.destinations import named_destinations
from dlt_sources.common.destinations.gdrive_rclone import (
    RcloneBlobConfig,
    RcloneBlobDestination,
    _parse_rclone_json_logs,
)
from dlt_sources.local.external_drives import (
    ExternalDriveEntry,
    compute_manifest_file_id,
    infer_sruth_candidates,
    is_cloud_excluded,
    iter_drive_manifest,
    load_external_drives_config,
    resolve_drive_entry,
    sync_external_drive_to_gdrive,
)


def test_named_destinations_registers_gdrive_rclone() -> None:
    factory = named_destinations("gdrive_rclone")
    alias_factory = named_destinations("raw_blob_gdrive")
    dest = factory(remote_name="gdrive", remote_root="cianfhoghlaim_raw/external_drives")
    assert isinstance(dest, RcloneBlobDestination)
    assert factory is alias_factory
    assert dest.remote_target_for("merged_harddrives") == "gdrive:cianfhoghlaim_raw/external_drives/merged_harddrives"
    assert (
        dest.build_remote_uri("merged_harddrives", "docs/test.pdf")
        == "gdrive://cianfhoghlaim_raw/external_drives/merged_harddrives/docs/test.pdf"
    )


def test_load_external_drives_config_missing_is_noop(tmp_path: Path) -> None:
    cfg = load_external_drives_config(tmp_path / "does_not_exist.yaml")
    assert cfg.drives == ()
    assert cfg.remote_name == "gdrive"


def test_load_external_drives_config_parses_yaml(tmp_path: Path) -> None:
    cfg_file = tmp_path / "external_drives.yaml"
    cfg_file.write_text(
        """
remote_name: gdrive_ultra
remote_root: archive/raw_drives
drives:
  - drive_id: hdd_1
    volume_label: MyHDD1
    mount_path: /Volumes/MyHDD1
    sensitivity_tier: personal
    exclude_from_cloud_paths:
      - "private_tax/**"
  - drive_id: vault_hdd
    volume_label: VaultHDD
    mount_path: /Volumes/VaultHDD
    sensitivity_tier: vault_local_only
""",
        encoding="utf-8",
    )
    cfg = load_external_drives_config(cfg_file)
    assert cfg.remote_name == "gdrive_ultra"
    assert cfg.remote_root == "archive/raw_drives"
    assert len(cfg.drives) == 2
    d1 = cfg.get_drive("hdd_1")
    assert d1 is not None
    assert d1.cloud_upload_allowed is True
    assert d1.exclude_from_cloud_paths == ("private_tax/**",)
    d2 = cfg.get_drive("vault_hdd")
    assert d2 is not None
    assert d2.cloud_upload_allowed is False


def test_vault_and_extra_cloud_exclusions() -> None:
    assert is_cloud_excluded("anything.txt", sensitivity_tier="vault_local_only") is True
    assert is_cloud_excluded("backup/dlithe_vault/case.pdf", sensitivity_tier="personal") is True
    assert is_cloud_excluded("keys/id_ed25519.key", sensitivity_tier="personal") is True
    assert (
        is_cloud_excluded(
            "private_tax/2025.pdf",
            sensitivity_tier="personal",
            extra_excludes=("private_tax/**",),
        )
        is True
    )
    assert is_cloud_excluded("photos/2024/holiday.jpg", sensitivity_tier="personal") is False


def test_iter_drive_manifest_scans_and_tags_sruth_candidates(tmp_path: Path) -> None:
    (tmp_path / "gaeilge_notes").mkdir()
    (tmp_path / "gaeilge_notes" / "seanfhocail.md").write_text("Ní neart go cur le chéile", encoding="utf-8")
    (tmp_path / "leaving_cert").mkdir()
    (tmp_path / "leaving_cert" / "maths_2025.pdf").write_bytes(b"%PDF-1.4")
    (tmp_path / "dlithe_vault").mkdir()
    (tmp_path / "dlithe_vault" / "secret.pdf").write_bytes(b"%PDF-1.4")
    (tmp_path / ".DS_Store").write_bytes(b"junk")
    (tmp_path / ".Spotlight-V100").mkdir()
    (tmp_path / ".Spotlight-V100" / "store.db").write_bytes(b"junk")

    drive = ExternalDriveEntry(
        drive_id="test_hdd",
        volume_label="test_hdd",
        mount_path=tmp_path,
        sensitivity_tier="personal",
    )
    dest = RcloneBlobDestination(RcloneBlobConfig())
    rows = list(iter_drive_manifest(drive, dest))
    by_rel = {r["relative_path"]: r for r in rows}

    assert ".DS_Store" not in by_rel
    assert ".Spotlight-V100/store.db" not in by_rel
    assert set(by_rel.keys()) == {
        "gaeilge_notes/seanfhocail.md",
        "leaving_cert/maths_2025.pdf",
        "dlithe_vault/secret.pdf",
    }
    assert "ciancheiltis" in by_rel["gaeilge_notes/seanfhocail.md"]["sruth_candidates"]
    assert "oideachais" in by_rel["leaving_cert/maths_2025.pdf"]["sruth_candidates"]
    assert by_rel["leaving_cert/maths_2025.pdf"]["triage_status"] == "unassigned"
    assert by_rel["leaving_cert/maths_2025.pdf"]["file_id"] == compute_manifest_file_id(
        "test_hdd", "leaving_cert/maths_2025.pdf"
    )
    # Vault file is cataloged locally but blocked from Google Drive
    vault_row = by_rel["dlithe_vault/secret.pdf"]
    assert vault_row["gdrive_uri"] is None
    assert vault_row["sync_state"] == "skipped_vault_local_only"
    assert vault_row["sensitivity_tier"] == "vault_local_only"


def test_vault_local_only_drive_blocks_cloud_sync(tmp_path: Path) -> None:
    drive = ExternalDriveEntry(
        drive_id="vault_drive",
        volume_label="vault_drive",
        mount_path=tmp_path,
        sensitivity_tier="vault_local_only",
    )
    with pytest.raises(PermissionError, match="vault_local_only"):
        sync_external_drive_to_gdrive(drive)


def test_rclone_command_builder_and_json_log_parsing(tmp_path: Path) -> None:
    dest = RcloneBlobDestination(RcloneBlobConfig(remote_name="gdrive", remote_root="raw/drives"))
    cmd = dest.build_copy_command(
        tmp_path,
        "merged_harddrives",
        extra_excludes=("tmp/**",),
        dry_run=True,
        use_caffeinate=False,
    )
    assert cmd[:4] == ["rclone", "copy", str(tmp_path), "gdrive:raw/drives/merged_harddrives"]
    assert "--drive-stop-on-upload-limit" in cmd
    assert "--dry-run" in cmd
    assert "--use-json-log" in cmd
    assert "tmp/**" in cmd
    assert "**/dlithe_vault/**" in cmd

    sample_logs = "\n".join(
        [
            '{"level":"info","msg":"stats","stats":{"bytes":1048576,"transfers":12,"errors":0}}',
            '{"level":"error","msg":"googleapi: Error 403: User rate limit exceeded., userRateLimitExceeded"}',
        ]
    )
    b_tx, f_tx, errs, hit_limit = _parse_rclone_json_logs(sample_logs)
    assert b_tx == 1048576
    assert f_tx == 12
    assert errs == 1
    assert hit_limit is True


def test_sync_volume_mocked_subprocess(tmp_path: Path) -> None:
    dest = RcloneBlobDestination(RcloneBlobConfig())
    fake_proc = MagicMock()
    fake_proc.returncode = 0
    fake_proc.stderr = '{"level":"info","msg":"done","stats":{"bytes":2048,"transfers":2,"errors":0}}\n'

    with (
        patch.object(RcloneBlobDestination, "is_available", return_value=True),
        patch("dlt_sources.common.destinations.gdrive_rclone.subprocess.run", return_value=fake_proc) as run_mock,
    ):
        receipt = dest.sync_volume(tmp_path, "merged_harddrives", dry_run=True, use_caffeinate=False)

    assert run_mock.called
    assert receipt.returncode == 0
    assert receipt.bytes_transferred == 2048
    assert receipt.files_transferred == 2
    assert receipt.hit_upload_limit is False
    assert receipt.dry_run is True


def test_resolve_drive_entry_adhoc_fallback() -> None:
    entry = resolve_drive_entry("merged_harddrives", mount_path="/Volumes/merged_harddrives")
    assert entry.drive_id == "merged_harddrives"
    assert entry.mount_path == Path("/Volumes/merged_harddrives")
    assert infer_sruth_candidates("random/folder/file.bin") == ["unassigned"]
