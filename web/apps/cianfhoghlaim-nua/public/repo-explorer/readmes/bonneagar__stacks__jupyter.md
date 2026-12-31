# Jupyter (`bonneagar/stacks/jupyter/`)

Self-hosted **JupyterLab & Literate Notebook Server** (`jupyter.cianfhoghlaim.ie` / `notebooks.cianfhoghlaim.ie` on `:8889`) replacing the legacy public Marimo server and backing the 84 `.ipynb` notebooks under `notebooks/jupyter/` plus Google ADK's `jupyter_tools.py`.

## 4-Layer Security & Secret Posture

- **Pangolin EE `1.29.1` + TinyAuth `v5.2.0` ForwardAuth**: Exposed strictly behind Traefik `tinyauth-browser` ForwardAuth (`compose.tinyauth-guard.yaml`) enforcing **Pocket ID `v3.0.0`** passkey login (`eolas@cianfhoghlaim.ie`, groups `admin,researchers`) and `secure-headers` before reaching `:8889`.
- **Loopback Host Binding**: Host port binds `127.0.0.1:8889:8889` (`ufw` + `DOCKER-USER` WAN shield).
- **Multi-Provider Locket `v0.4.0` `0400` RAM `tmpfs`**: Hydrates `JUPYTER_TOKEN`, `LITELLM_API_KEY`, and `MOTHERDUCK_TOKEN` from Infisical (`dev-baile`, with optional OpenBao failover) into `/run/secrets/locket/secrets.env` without touching persistent disk.
