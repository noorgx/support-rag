# GPU image locally (BASE=pytorch/pytorch:2.11.0-cuda12.8-cudnn9-runtime), slim CPU image in CI.
ARG BASE=python:3.12-slim
FROM ${BASE}
ARG TORCH=cpu
ENV PIP_BREAK_SYSTEM_PACKAGES=1 PIP_NO_CACHE_DIR=1 HF_HOME=/models PYTHONUNBUFFERED=1
WORKDIR /srv
RUN if [ "$TORCH" = "cpu" ]; then pip install torch==2.11.0 --index-url https://download.pytorch.org/whl/cpu; fi
COPY pyproject.toml .
RUN pip install $(python -c "import tomllib;d=tomllib.load(open('pyproject.toml','rb'))['project'];print(' '.join(d['dependencies']+d['optional-dependencies']['test']))")
COPY app ./app
COPY tests ./tests
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
