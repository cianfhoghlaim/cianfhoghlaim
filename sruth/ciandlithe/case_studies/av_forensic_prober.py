# Licence: BUSL-1.1 v2 CIANDLITHE edition (per LICENSE.md)
"""Zero-Egress Local `ffprobe` Audio/Video Forensic Prober (`sruth/ciandlithe`).

Inventories all `.opus`, `.mov`, `.mp4`, and `.m4a` exhibits across the private vault
into `ciandlithe_private.case_av_forensic_inventory`, recording:
  - SHA-256 hash & byte size
  - Duration (seconds), codec, sample-rate / resolution, and container `creation_time`
    via local `/opt/homebrew/bin/ffprobe` (or `shutil.which("ffprobe")`)
  - Filename timestamp hints (e.g. WhatsApp `PTT-20240914-WA0003.opus` or `22_09_2024`)
  - `track_isolation` (`CRIMINAL_HOLD` for threat/assault/RVH/voice-note holds)

Zero external network calls; never modifies raw media files.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import duckdb

from .private_case_engine import DEFAULT_PRIVATE_CASES_DB

AV_EXTS: frozenset[str] = frozenset({".opus", ".mov", ".mp4", ".m4a", ".wav"})
_PTT_DATE_RE = re.compile(r"(?:PTT|AUD|VID)[-_](20[12]\d)(0[1-9]|1[0-2])(0[1-9]|[12]\d|3[01])", re.IGNORECASE)
_DMY_FILENAME_RE = re.compile(r"(?<!\d)(0[1-9]|[12]\d|3[01])[-_](0[1-9]|1[0-2])[-_](20[12]\d|\d{2})(?!\d)")
_YMD_FILENAME_RE = re.compile(r"(?<!\d)(20[12]\d)[-_](0[1-9]|1[0-2])[-_](0[1-9]|[12]\d|3[01])(?!\d)")


def init_av_forensic_schema(con: duckdb.DuckDBPyConnection) -> None:
    con.execute("CREATE SCHEMA IF NOT EXISTS ciandlithe_private")
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS ciandlithe_private.case_av_forensic_inventory (
            artifact_id VARCHAR PRIMARY KEY,
            case_id VARCHAR NOT NULL,
            sub_folder VARCHAR NOT NULL,
            file_name VARCHAR NOT NULL,
            file_ext VARCHAR NOT NULL,
            sha256 VARCHAR NOT NULL,
            file_size_bytes BIGINT NOT NULL,
            duration_seconds DOUBLE,
            codec_name VARCHAR NOT NULL,
            stream_detail VARCHAR NOT NULL,
            inferred_date_iso VARCHAR,
            date_source VARCHAR NOT NULL,
            track_isolation VARCHAR NOT NULL,
            probed_at_utc VARCHAR NOT NULL
        )
        """
    )


def _infer_filename_date(fname: str) -> tuple[str | None, str]:
    m = _PTT_DATE_RE.search(fname)
    if m:
        return f"{m.group(1)}-{m.group(2)}-{m.group(3)}", "whatsapp_ptt_filename"
    m2 = _YMD_FILENAME_RE.search(fname)
    if m2:
        return f"{m2.group(1)}-{m2.group(2)}-{m2.group(3)}", "ymd_filename"
    m3 = _DMY_FILENAME_RE.search(fname)
    if m3:
        yr = m3.group(3)
        if len(yr) == 2:
            yr = f"20{yr}"
        return f"{yr}-{m3.group(2)}-{m3.group(1)}", "dmy_filename"
    return None, "none"


def _run_ffprobe(path: Path, ffprobe_bin: str | None) -> dict[str, Any]:
    if not ffprobe_bin or not path.is_file():
        return {"duration": None, "codec": "unprobed", "detail": "", "creation_time": None}
    try:
        proc = subprocess.run(
            [
                ffprobe_bin,
                "-v",
                "quiet",
                "-print_format",
                "json",
                "-show_format",
                "-show_streams",
                str(path),
            ],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        if proc.returncode != 0 or not proc.stdout.strip():
            return {"duration": None, "codec": "ffprobe_error", "detail": "", "creation_time": None}
        data = json.loads(proc.stdout)
        fmt = data.get("format") or {}
        streams = data.get("streams") or []
        dur_raw = fmt.get("duration")
        dur = round(float(dur_raw), 2) if dur_raw is not None else None
        codecs = [str(s.get("codec_name")) for s in streams if s.get("codec_name")]
        codec_str = "+".join(dict.fromkeys(codecs)) if codecs else "unknown"
        details = []
        for s in streams[:2]:
            if s.get("sample_rate"):
                details.append(f"{s['sample_rate']}Hz")
            if s.get("width") and s.get("height"):
                details.append(f"{s['width']}x{s['height']}")
        tags = fmt.get("tags") or {}
        ctime = tags.get("creation_time") or tags.get("date")
        ctime_iso = str(ctime)[:10] if ctime and re.match(r"^20[12]\d-\d{2}-\d{2}", str(ctime)) else None
        return {
            "duration": dur,
            "codec": codec_str[:64],
            "detail": ", ".join(details)[:80],
            "creation_time": ctime_iso,
        }
    except Exception:
        return {"duration": None, "codec": "ffprobe_exception", "detail": "", "creation_time": None}


def probe_vault_av_exhibits(
    db_path: Path = DEFAULT_PRIVATE_CASES_DB,
    *,
    case_id: str | None = None,
) -> dict[str, Any]:
    """Probe all indexed `.opus`, `.mov`, `.mp4`, `.m4a` vault artifacts via local `ffprobe`."""
    ffprobe_bin = shutil.which("ffprobe") or (
        "/opt/homebrew/bin/ffprobe" if Path("/opt/homebrew/bin/ffprobe").is_file() else None
    )
    con = duckdb.connect(str(db_path))
    now_iso = datetime.now(UTC).isoformat()
    try:
        init_av_forensic_schema(con)
        if case_id is None:
            con.execute(
                "DELETE FROM ciandlithe_private.case_av_forensic_inventory "
                "WHERE artifact_id NOT IN (SELECT artifact_id FROM ciandlithe_private.case_evidence_artifacts)"
            )
        q = (
            "SELECT artifact_id, case_id, sub_folder, file_name, source_path, sha256, file_ext, file_size_bytes "
            "FROM ciandlithe_private.case_evidence_artifacts "
            "WHERE lower(file_ext) IN ('.opus', '.mov', '.mp4', '.m4a', '.wav')"
        )
        params: list[Any] = []
        if case_id:
            q += " AND case_id = ?"
            params.append(case_id)
        rows = con.execute(q, params).fetchall()

        probed = 0
        total_duration_s = 0.0
        by_case: dict[str, int] = {}
        for aid, cid, subf, fname, spath, sha, fext, fsize in rows:
            info = _run_ffprobe(Path(spath), ffprobe_bin)
            f_date, f_src = _infer_filename_date(fname)
            inferred_date = f_date or info["creation_time"]
            date_src = f_src if f_date else ("container_creation_time" if info["creation_time"] else "undated")
            low = f"{cid}/{subf}/{fname}".lower()
            track = (
                "CRIMINAL_HOLD"
                if any(k in low for k in ("eric", "audio", "threat", "rvh", "brain_injury", "psni", "garda", "assault"))
                else "SHARED_FACT"
            )
            con.execute(
                """
                INSERT OR REPLACE INTO ciandlithe_private.case_av_forensic_inventory
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    aid,
                    cid,
                    subf,
                    fname,
                    fext.lower(),
                    sha,
                    int(fsize or 0),
                    info["duration"],
                    info["codec"],
                    info["detail"],
                    inferred_date,
                    date_src,
                    track,
                    now_iso,
                ],
            )
            probed += 1
            if info["duration"]:
                total_duration_s += float(info["duration"])
            by_case[cid] = by_case.get(cid, 0) + 1

        return {
            "ok": True,
            "ffprobe_available": ffprobe_bin is not None,
            "av_files_probed": probed,
            "total_duration_seconds": round(total_duration_s, 2),
            "by_case": by_case,
            "clearance_zone": "PRIVATE_VAULT",
            "zero_cloud_calls": True,
        }
    finally:
        con.close()


__all__ = ["AV_EXTS", "init_av_forensic_schema", "probe_vault_av_exhibits"]
