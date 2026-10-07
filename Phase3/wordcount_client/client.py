import rpyc
import time 
from time import perf_counter


keyword =input("Enter the keyword:")
text_reference=input("Enter the text_reference:")
if __name__ == "__main__":
    conn = rpyc.connect("load_balancer", 8888)
    print("Connected to load balancer")
    

    
    #not necessary , its an extra rpyc found,
    #ound,message=root.SearchforFile(keyword,text_reference)
    #if found 
        
    #print(message)
        
    start = perf_counter()
    result=conn.root.wordcount(keyword,text_reference)
    end=perf_counter()
    latency = (end - start) * 1000
    print(result , latency)
            


