#makes the to do list for aggregator
#runs at start asking ATLAS which files are there and puts one task
#per file on the tasks queue, telling aggregator how many results to expect
#then exits

import os
import time
import atlasopenmagic as atom
from analysis import defs
from messaging import Result_Queue, Task_Queue, connect, declare_everything, send

def main():
    #fraction made so can run on partial file list
    fraction = float(os.environ.get("FRACTION", "1.0"))
    
    #find all file URLs
    atom.set_release('2025e-13tev-beta')
    samples = atom.build_dataset(defs, skim="exactly4lep", 
                                 protocol="https", cache=True)
    tasks = [(name, url) for name in samples for url in samples[name]["list"]]
    print(f"Coordinator found {len(tasks)} files")
    
    #connect Rabbitmq
    connection = connect()
    channel = connection.channel()
    declare_everything(channel)
    
    #how many results to expect
    send(channel, Result_Queue, {"type": "expected", "n_tasks": len(tasks),
                                 "start_time": time.time(), "fraction": fraction})
    
    #one task per file
    for name, url in tasks:
        send(channel, Task_Queue, {"sample": name, "url": url, "fraction": fraction})
    print(f"Coordinator queued {len(tasks)} tasks, now exiting")        
    
    connection.close()
    
if __name__ == "__main__":
    main()