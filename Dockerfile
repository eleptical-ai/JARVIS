FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HOST=0.0.0.0 \
    PORT=8080 \
    JARVIS_SAFE_MODE=true

WORKDIR /app

# The gateway uses the Python standard library; no third-party runtime packages
# are installed into the production image.
COPY --chown=10001:10001 *.py /app/
COPY --chown=10001:10001 web/ /app/web/
COPY --chown=10001:10001 excel-addin/ /app/excel-addin/

RUN python -m py_compile /app/jarvis_cloud.py /app/jarvis_agent_core_v3.py /app/jarvis_tool_registry.py /app/jarvis_openai_responses.py /app/jarvis_multi_model_router.py /app/jarvis_ai_council.py \
    && useradd --uid 10001 --create-home --shell /usr/sbin/nologin jarvis \
    && chown -R 10001:10001 /app

USER 10001:10001
EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import os,urllib.request; urllib.request.urlopen('http://127.0.0.1:'+os.getenv('PORT','8080')+'/api/health',timeout=3).read()" || exit 1

CMD ["python", "jarvis_cloud.py"]
