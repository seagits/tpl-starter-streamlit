FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PORT=3000
WORKDIR /app

# Dependencies first, so they are reused when only the code changes.
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py data.py ./
COPY .streamlit ./.streamlit

RUN useradd --uid 10001 --create-home appuser
USER 10001

EXPOSE 3000
CMD ["sh", "-c", "exec streamlit run app.py --server.port ${PORT}"]
