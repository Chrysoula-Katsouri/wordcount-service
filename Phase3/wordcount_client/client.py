import rpyc
import time 
import sys
from time import perf_counter

def makeRequest(keyword, text_reference):
    """Connects to the load balancer and calls the function to count the occurrences of keyword in text_reference.

    Args:
        keyword (str): The keyword to count
        text_reference (str): The name of the text file in which to search

    Returns:
        (int, float): The number of occurrences and the execution latency of the request
    """
    conn = rpyc.connect("load_balancer", 8888) #Connect with LoadBlancer 

    start = perf_counter()
    result=conn.root.wordcount(keyword,text_reference)
    end=perf_counter()
    latency = (end - start) * 1000
    conn.close()
    return result, latency

if __name__ == "__main__":
    keyword = sys.argv[1]
    text_reference = sys.argv[2]
    result, latency = makeRequest(keyword, text_reference)
    if result == -1:
        # the server returns -1 when the text file does not exist
        print("The file '" + text_reference + "' does not exist on the server.")
    else:
        print(
            "Request: number of occurrences of '", keyword, "' in '", text_reference, "'\n",
            "   Reply:   ", result, "occurrences\n",
            "   Latency: ", latency, "ms"
        )
