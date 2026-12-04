# one image for all three python programs (coordinator, worker, aggregator)
#docker-compose.yml chooses which program each container runs

#start from official image that already has python 3.11 on Linux 
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY *.py ./
CMD ["python", "-u", "worker.py"]
