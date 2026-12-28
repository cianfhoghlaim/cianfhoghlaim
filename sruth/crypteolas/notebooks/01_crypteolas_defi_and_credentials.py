# /// script
# requires-python = ">=3.13,<3.15"
# dependencies = [
#     "marimo>=0.13.0",
#     "pydantic>=2.10.0",
#     "cianfhoghlaim-web3-credentials",
# ]
# ///
"""Crypteolas Interactive Notebook — DeFi Protocol Intel, Soulbound Credentials & x402."""

import marimo

__generated_with = "0.13.0"
app = marimo.App(width="medium", app_title="Crypteolas — DeFi & Soulbound Credentials")


@app.cell
def _():
    import json

    import marimo as mo
    from cianfhoghlaim.web3_credentials import (
        ACHIEVEMENT_TOKEN_ABI,
        CRED_ANCHOR_ABI,
        REVOCATION_LIST_ABI,
        SoulboundCredential,
        build_merkle_proof,
        compute_evidence_hash,
        compute_merkle_root,
        verify_soulbound_credential,
    )

    return (
        ACHIEVEMENT_TOKEN_ABI,
        CRED_ANCHOR_ABI,
        REVOCATION_LIST_ABI,
        SoulboundCredential,
        build_merkle_proof,
        compute_evidence_hash,
        compute_merkle_root,
        json,
        mo,
        verify_soulbound_credential,
    )


@app.cell
def _(mo):
    mo.md(
        """
        # Crypteolas — DeFi Protocol Intel, Soulbound Credentials & x402

        Interactive workbench for deterministic `keccak256`/`sha256` evidence hashing,
        OpenZeppelin-compatible Merkle batch verification (`CredAnchor`), Soulbound
        `AchievementToken` ABI inspection, and `x402` HTTP 402 payment-challenge previews.
        """
    )


@app.cell
def _(mo):
    student_input = mo.ui.text(
        value="0x" + "ab" * 20,
        label="Student EVM Address",
        full_width=True,
    )
    subject_input = mo.ui.dropdown(
        options=["mathematics", "gaeilge", "chemistry", "geography", "english", "computer_science"],
        value="mathematics",
        label="Leaving Cert Subject",
    )
    algo_input = mo.ui.dropdown(
        options=["keccak256", "sha256"],
        value="keccak256",
        label="Hash Algorithm",
    )
    evidence_input = mo.ui.text_area(
        value='{"quest": "lc-maths-hl-trig-01", "grade": "H1", "year": 2026}',
        label="Evidence Payload (JSON)",
        full_width=True,
    )
    mo.vstack([student_input, mo.hstack([subject_input, algo_input]), evidence_input])
    return algo_input, evidence_input, student_input, subject_input


@app.cell
def _(
    SoulboundCredential,
    algo_input,
    build_merkle_proof,
    compute_evidence_hash,
    compute_merkle_root,
    evidence_input,
    json,
    mo,
    student_input,
    subject_input,
    verify_soulbound_credential,
):
    try:
        evidence_obj = json.loads(evidence_input.value)
        ev_hash = compute_evidence_hash(evidence_obj, algorithm=algo_input.value)
        peer_hash = compute_evidence_hash(
            {"quest": "peer-anchor-leaf", "year": 2026}, algorithm=algo_input.value
        )
        root = compute_merkle_root([ev_hash, peer_hash], algorithm=algo_input.value)
        proof = build_merkle_proof([ev_hash, peer_hash], ev_hash, algorithm=algo_input.value)
        cred = SoulboundCredential(
            student_address=student_input.value,
            badge_id=f"badge-{subject_input.value}-001",
            subject=subject_input.value,
            evidence=evidence_obj,
            evidence_hash=ev_hash,
            batch_id="2026-12-14",
            merkle_root=root,
            merkle_proof=proof,
        )
        verification = verify_soulbound_credential(cred, algorithm=algo_input.value)
        status_md = mo.md(
            f"""
            ### Verification Result: `{"VALID" if verification.valid else "INVALID"}`
            - **Evidence Hash ({algo_input.value})**: `{ev_hash}`
            - **Daily Merkle Root (`CredAnchor`)**: `{root}`
            - **Proof Depth**: `{len(proof)}`
            - **Soulbound Enforced**: `{verification.soulbound_enforced}`
            """
        )
    except (ValueError, TypeError) as exc:
        status_md = mo.md(f"**Error**: `{exc}`")
    mo.output.replace(status_md)


@app.cell
def _(ACHIEVEMENT_TOKEN_ABI, CRED_ANCHOR_ABI, REVOCATION_LIST_ABI, mo):
    rows = [
        {
            "contract": name,
            "functions": len([e for e in abi if e.get("type") == "function"]),
            "events": len([e for e in abi if e.get("type") == "event"]),
        }
        for name, abi in [
            ("AchievementToken", ACHIEVEMENT_TOKEN_ABI),
            ("CredAnchor", CRED_ANCHOR_ABI),
            ("RevocationList", REVOCATION_LIST_ABI),
        ]
    ]
    mo.output.replace(
        mo.ui.table(rows, label="Canonical Soulbound & Anchor Contract ABIs")
    )


@app.cell
def _(mo):
    from cianfhoghlaim.web3_credentials import (
        evaluate_peg_collateral_dynamics,
        pchip_monotone_interp,
    )

    _knots_x = [1_000.0, 25_000.0, 100_000.0, 500_000.0, 2_000_000.0]
    _knots_y = [0.8, 3.2, 8.5, 29.0, 94.0]
    _eval_x = [10_000.0, 100_000.0, 1_000_000.0]
    _slip = pchip_monotone_interp(_knots_x, _knots_y, _eval_x)
    _ode = evaluate_peg_collateral_dynamics()
    mo.md(
        f"""
        ### Mathematical Stability & Monotone Slippage Curve (PCHIP + 2D ODE)
        - **Slippage at $10k / $100k / $1M:** `{_slip[0]:.2f}` / `{_slip[1]:.2f}` / `{_slip[2]:.2f}` bps
        - **Equilibrium Classification:** `{_ode['classification']}`
        - **Asymptotically Stable:** `{_ode['asymptotically_stable']}` (`max Re(lambda) = {_ode['max_real_part']}`)
        - **Distance to Hopf Boundary:** `{_ode['distance_to_hopf_boundary']}`
        """
    )


if __name__ == "__main__":
    app.run()
