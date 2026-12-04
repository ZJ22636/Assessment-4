#shared rabbitmq helpers
#As every container needs to connect to rabbitmq and use same queue
#names so that code lives here once instead of copied into three files

import json
import os
import time
import pika

Rabbit_host = os.environ.get("RABBIT_HOST", "rabbitmq") #container name in docker compose
Task_Queue = "tasks" 
Result_Queue = "results"
Control_Exchange = "control"

def connect(retries=30, wait=2):
    #Connect to rabbitmq retrying while it starts up
    # heartbeat checks connection still live every ten mins
    params = pika.ConnectionParameters(host=Rabbit_host, heartbeat=600,
                                       blocked_connection_timeout=300)
    for attempt in range(1, retries + 1):
        try:
            return pika.BlockingConnection(params)
        except pika.exceptions.AMQPConnectionError:
            print(f"RabbitMQ not ready (attempt {attempt}/{retries}) waiting {wait}s")
            time.sleep(wait)
    raise RuntimeError(f"Could not connect to RabbitMQ at '{Rabbit_host}'")

def declare_everything(channel):
    #Create queues and exchange
    #durable=True so survives restart
    channel.queue_declare(queue=Task_Queue, durable=True)
    channel.queue_declare(queue=Result_Queue, durable=True)
    
    #fanout exchange so every message to every queue bound to it
    channel.exchange_declare(exchange=Control_Exchange, exchange_type="fanout")
    
def send(channel, queue, message):
    #send dict as JSON text to queue
    #delivery mode =2 so saves to 
    channel.basic_publish(exchange="", routing_key=queue, body = json.dumps(message),
                          properties = pika.BasicProperties(delivery_mode=2),
                          )
    