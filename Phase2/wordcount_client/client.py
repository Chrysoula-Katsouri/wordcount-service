import rpyc
import time 
import sys
from time import perf_counter

def makeRequest(keyword, text_reference):
    """Connects to the server and calls its function to count the occurrences of keyword in text_reference.

    Args:
        keyword (str): The keyword to count
        text_reference (str): The name of the text file in which to search

    Returns:
        (int, float): The number of occurrences and the execution latency of the request
    """
    # keyword =input("Enter the keyword:")
    # text_reference=input("Enter the text_reference:")

    conn = rpyc.connect("server", 12345)
    
    #not necessary , its an extra rpyc found,
    #ound,message=root.SearchforFile(keyword,text_reference)
    #if found 
        
    #print(message)
        
    start = perf_counter()
    result = conn.root.wordcount(keyword,text_reference)
    end = perf_counter()
    latency = (end - start) * 1000

    conn.close()

    return result, latency    

if __name__ == "__main__":
    keyword = sys.argv[1]
    text_reference = sys.argv[2]
    result, latency = makeRequest(keyword, text_reference)
    print(
        "Request: number of occurrences of '", keyword, "' in '", text_reference, "'\n",
        "   Reply:   ", result, "occurrences\n",
        "   Latency: ", latency, "ms"
    )
