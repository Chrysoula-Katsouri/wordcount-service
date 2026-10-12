import threading
import time
import datetime
import string
import matplotlib.pyplot as plt
from client import makeRequest
from math import floor

def plot(rates, avg_latencies, tail_latencies):
    """Creates one plot with the execution latency and one with the 99%ile latency for each rate.
    Saves the plots in the plots folder.

    Args:
        rates (list): The rates per second at which requests have been sent
        avg_latencies (list): The measured average latencies for each rate.
        tail_latencies (list): The measured 99%ile tail latencies for each rate.
    """
    # plot 1
    plt.xlabel("rate [requests per second]")
    plt.ylabel("execution latency [ms]")
    plt.grid(True)
    plt.plot(rates, avg_latencies, 'ob--')
    plt.savefig("plots/plot1_" + datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=2))).strftime("%d-%m-%Y_%H-%M-%S"))
    plt.close()

    # plot 2
    plt.xlabel("rate [requests per second]")
    plt.ylabel("99%ile latency [ms]")
    plt.grid(True)
    plt.plot(rates, tail_latencies, 'ob--')
    plt.savefig("plots/plot2_" + datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=2))).strftime("%d-%m-%Y_%H-%M-%S"))
    plt.close()

def getWordList():
    """Creates and returns a list of words from the words.txt file that will be used as keywords.

    Returns:
        list: A list of words to use as keywords
    """
    with open("words.txt", "r", encoding="utf-8") as file:
        text = file.read()
        words = text.split()
    return list(set(words)) # to remove duplicates and shuffle

def callAndSave(latencies, keyword):
    """Calls the client method to make a request with the given keyword and appends the latency of the request to the given list.

    Args:
        latencies (list): A list of measured latencies of the different requests
        keyword (str): The keyword which is used for the request
    """
    # ret = makeRequest(keyword, "Mozart.txt")
    # ret = makeRequest("author", "Mozart.txt") # doesn't work !!
    latencies.append((makeRequest(keyword, "Mozart.txt"))[1])
    # avg_latencies[index] += ret[1]
    # tail_latencies[index] += ?

def createThreads(threads, keywords, nr_requests, latencies):
    """Creates a thread for every request that will be sent at the current rate.

    Args:
        threads (list): A list of threads to start and join them later
        keywords (list): A list of keywords to be used for the requests
        nr_requests (int): The number of threads to be created, i.e. requests to be made
        latencies (list): A list of measured latencies of the different requests
    """
    for i in range(nr_requests):
        threads.append(threading.Thread(target=callAndSave, args=(latencies, keywords[i].strip(string.punctuation))))

if __name__ == "__main__":
    
    rates = [50.0, 70.0, 90.0, 110.0, 130.0]
    duration = 4 # in number of seconds

    avg_latencies = [0.0] * len(rates)
    tail_latencies = [0.0] * len(rates)

    all_keywords = getWordList()
    curr_index = 0
    
    for i in range(len(rates)):

        rate = rates[i]
        curr_no_requests = int(rate * duration)

        threads = []
        curr_latencies = []

        # Create all threads for the current rate
        if curr_index + curr_no_requests > len(all_keywords):
            curr_index = 0
        keywords = all_keywords[curr_index:curr_index+curr_no_requests]
        createThreads(threads, keywords, curr_no_requests, curr_latencies)
        curr_index += curr_no_requests

        starttime = time.perf_counter()

        # Start each thread
        t0 = 0.0
        for t in threads:
            t1 = time.perf_counter() # after
            tsleep = 1.0/rate - (t1 - t0)
            time.sleep(0.0 if (t0 == 0.0 or tsleep < 0.0) else tsleep) # wait before starting to ensure the correct rate
            t0 = time.perf_counter() # before
            t.start() # starts the thread, i.e. starts the requests, but doesn't wait for the reply to return
        
        invoketime = time.perf_counter() - starttime
        
        # Wait for all threads to finish, i.e. replies from the server to return
        for t in threads:
            t.join()

        endtime = time.perf_counter() - starttime

        avg_latencies[i] = sum(curr_latencies) / curr_no_requests
        tail_index = floor(0.99 * curr_no_requests)
        tail_latencies[i] = sorted(curr_latencies)[tail_index]

        print("*** Requests at rate", rate, "per second took", invoketime, "seconds to be invoked (should be ~", duration, "seconds), and", endtime-invoketime, "more seconds to end (should be roughly", avg_latencies[i]/1000.0, "seconds)")
    
    plot(rates, avg_latencies, tail_latencies)
