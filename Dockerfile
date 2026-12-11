FROM python:3.11-slim
RUN apt-get update && apt-get install -y --no-install-recommends texlive-latex-recommended texlive-latex-extra texlive-fonts-recommended && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements*.txt ./
RUN pip install --no-cache-dir -r requirements-dev.txt
COPY . .
RUN useradd --system --create-home wizard
USER wizard
ENV RESUME_WIZARD_PDF=1 PYTHONDONTWRITEBYTECODE=1
EXPOSE 8000
CMD ["python","-m","uvicorn","webapp:app","--host","0.0.0.0","--port","8000"]
