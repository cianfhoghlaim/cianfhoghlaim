FROM python:3.13-slim-bookworm

RUN groupadd --gid 65532 jupyter && useradd --uid 65532 --gid 65532 -m -d /home/jupyter jupyter

RUN pip install --no-cache-dir \
    "jupyterlab>=4.4,<5" \
    "jupytext>=1.16" \
    "nbclient>=0.10" \
    "nbformat>=5.10" \
    "ipywidgets>=8.1" \
    "anywidget>=0.9" \
    "traitlets>=5.14" \
    "duckdb>=1.5.5" \
    "ibis-framework[duckdb]>=9.0" \
    "pyarrow>=15" \
    "pandas>=2.2" \
    "altair>=5.0"

USER 65532:65532
WORKDIR /workspace/notebooks
EXPOSE 8889
CMD ["jupyter", "lab", "--ip=0.0.0.0", "--port=8889", "--no-browser"]
