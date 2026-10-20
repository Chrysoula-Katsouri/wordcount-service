import redis
import rpyc
import string
import time
import threading
print_lock = threading.Lock() 

from rpyc.utils.server import ThreadedServer # or ForkingServer
import os
from os import path

r = redis.Redis(host='redis', port=6379, decode_responses=True)
# Check that Redis is reachable (prints True)
print(r.ping())

class MyService(rpyc.Service):
    
    # Check if the text file exists in the "Texts" folder
    def exposed_searchforfile(self,keyword , text_reference ):
        file_path = os.path.join("Texts", text_reference)
        
        if os.path.isfile(file_path) == False:
            return False,("I did not find the file "+str(text_reference)+'. Please check the directory path, spelling, and try again. ')
        else :
            return True,('file found. Beginning the service.')
            
    # Open the file and return its words as a list
    def exposed_openthefile(self,keyword,text_reference):
        
        found, message = self.exposed_searchforfile(keyword, text_reference)

        if found:
          file_path = os.path.join("Texts", text_reference)
          with open(file_path, "r", encoding="utf-8") as file:
            text = file.read()

            # Tokenize into words by splitting on spaces
            tokens = text.split()
            
            return tokens

    # Count how many times the keyword appears in the file
    def exposed_wordcount(self,keyword,text_reference):
        # ask redis, if the key isn't cached in Redis, server starts the implementation
        key = text_reference + ":" + keyword 
        cached_result = r.get(key) 
        if cached_result is not None:
            with print_lock:
                print(f"CACHE HIT: {key}, result = {cached_result}", flush=True)
            return int(cached_result)
        # Cache miss: count the words
        with print_lock:
            print(f"CACHE MISS: {key}", flush=True)
        tokens=self.exposed_openthefile(keyword,text_reference)
        # File not found
        if tokens==None:
            return -1
        # Count matches, ignoring punctuation around words
        count=0
        for w in tokens :
            word=w.strip(string.punctuation)
            if word==keyword:
                    count=count+1

        # store the answer   
        r.set(key, count)
        return count

# Start the server on port 12345
if __name__ == "__main__":
    # The server waits on port 12345 for the load balancer to connect
    # (load_balancer.py: asyncio.open_connection(chosen_server, 12345)).
    # ThreadedServer creates a new thread for every connection.
    server = ThreadedServer(MyService, port = 12345) 
    server.start()
