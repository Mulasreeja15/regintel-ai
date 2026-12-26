FROM python:3.12-slim
WORKDIR /app
RUN useradd -m -u 1000 appuser
COPY --chown=appuser:appuser . /app
USER appuser
EXPOSE 7860
RUN python setup_browser.py
CMD ["python", "app.py"]
