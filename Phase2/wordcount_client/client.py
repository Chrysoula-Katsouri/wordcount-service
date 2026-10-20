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
    # Open a connection to the RPyC server.
    # "server" is the hostname of the server (e.g. the service name in Docker),
    # and 12345 is the port it listens on.
    conn = rpyc.connect("server", 12345)
    
    # Start the timer right before the remote call.   
    start = perf_counter()
    # Call the server's exposed "wordcount" method; it returns the number of
    # occurrences of the keyword in the given text file.
    result = conn.root.wordcount(keyword,text_reference)
    # Stop the timer right after the reply arrives.
    end = perf_counter()
    latency = (end - start) * 1000

    # Close the connection to free resources on both client and server.
    conn.close()

    return result, latency    

if __name__ == "__main__":
    # First argument: the keyword to search for.
    keyword = sys.argv[1]
    # Second argument: the name of the text file on the server.
    text_reference = sys.argv[2]
    # Send the request and get back the count and latency.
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
