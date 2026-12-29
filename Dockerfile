FROM python:3.11-slim
WORKDIR /app
COPY pyproject.toml ./
COPY src ./src
RUN pip install --no-cache-dir .
RUN useradd --create-home analyst && mkdir /app/uploads && chown analyst:analyst /app/uploads
USER analyst
EXPOSE 8000
CMD ["uvicorn", "analyst.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
