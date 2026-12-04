#worker
#each copy takes a task from tasks queue processes file
#and then sends a histogram to results queue
#only acknowledges task when done and sent to results queue
#so don't fail on tasks
#stops when aggregator says 

import json
import socket
import time
from analysis import process_file
from messaging import (Control_Exchange, Result_Queue, Task_Queue, connect, declare_everything, send)

#containers unique name
Worker_name = socket.gethostname()
Max_attempts = 3

#called by pika when message arrives
def handle_task(channel, method, properties, body):
    task = json.loads(body) #turn json text back into dict
    file_name = task["url"].split("/")[-1]
    print(f"[{Worker_name}] processing {file_name}")
    start = time.time()
    
    result = None
    for attempt in range(1, Max_attempts + 1):
        try:
            result = process_file(task["url"], task["sample"],
                                  task["fraction"])
            break
        except Exception as err:
            print(f"[{Worker_name}] attempt {attempt} failed: {err}")
            time.sleep(5)
    
    if result is None:
        result = {"sample": task["sample"], "url": task["url"], "error": f"failed after {Max_attempts} attempts"}
    
    result["type"] = "result"
    result["worker"] = Worker_name
    result["seconds"] = round(time.time() - start, 1)
    send(channel, Result_Queue, result)
    
    #if container crashes give same task to another worker 
    channel.basic_ack(delivery_tag=method.delivery_tag)
    print(f"[{Worker_name}] done {file_name} in {result['seconds']}s")
    
#called when aggregator sends control message    
def handle_control(channel, method, properties, body):
    if json.loads(body).get("type") == "stop":
        print(f"[{Worker_name}] stop received, shutting down")
        channel.stop_consuming()
        
def main():
    connection = connect()
    channel = connection.channel()
    declare_everything(channel)
    
    #private queue for copy of every control broadcast
    control_queue = channel.queue_declare(queue="", exclusive=True).method.queue
    channel.queue_bind(exchange=Control_Exchange, queue=control_queue)
    
    #take one task at a time 
    channel.basic_qos(prefetch_count=1)
    channel.basic_consume(queue=Task_Queue, on_message_callback=handle_task, auto_ack=False)
    channel.basic_consume(queue=control_queue, on_message_callback=handle_control, auto_ack=True)
    
    print(f"[{Worker_name}] waiting for tasks")
    #loops until stop consuming
    channel.start_consuming()
    connection.close()
    
if __name__ == "__main__":
    main()
                