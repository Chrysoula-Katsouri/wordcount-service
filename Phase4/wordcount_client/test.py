import threading
import rpyc
import time 
from time import perf_counter 
keyword =input("Enter the keyword:")
text_reference=input("Enter the text_reference:")
number_of_requests = 5
def handle_request(keyword,text_reference):
    conn = rpyc.connect("load_balancer", 8888)
    print("Connected to load balancer")
        
    
        
        
            
    start = perf_counter()
    result=conn.root.wordcount(keyword,text_reference)
    end=perf_counter()
    latency = (end - start) * 1000
    
    print(result , latency)
    conn.close()

                
    
# Creating multiple threads
threads = [threading.Thread(target=handle_request, args=(keyword, text_reference)) for i in range(number_of_requests)] 

for thread in threads:
    thread.start()

for thread in threads:
    thread.join()

