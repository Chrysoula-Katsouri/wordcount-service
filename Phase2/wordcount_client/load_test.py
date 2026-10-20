import threading
import time
import datetime
import string
import argparse
import random
import os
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
    plt1 = plt.subplot(121)
    plt.xlabel("rate (requests per second)")
    plt.ylabel("average execution latency (milliseconds)")
    plt.xticks(rates)
    plt.grid(True)
    plt.plot(rates, avg_latencies, 'ob--')

    # plot 2
    plt.subplot(122, sharex=plt1, sharey=plt1)
    plt.xlabel("rate (requests per second)")
    plt.ylabel("99th-percentile latency (milliseconds)")
    plt.grid(True)
    plt.plot(rates, tail_latencies, 'og--')
    
    plt.tight_layout()
    dir_path = "plots"
    if not os.path.exists(dir_path):
        os.makedirs(dir_path)
    #folder for the plots 
    plot_path = dir_path + "/plot_" + datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=2))).strftime("%Y%m%d-%H%M%S")
    plt.savefig(plot_path)
    plt.close()
    print("Plot saved under", plot_path)

def getWordList(wordfile):
    """Creates and returns a list of words from the words.txt file that will be used as keywords.

    Returns:
        list: A randomly sorted list of distinct words to use as keywords
    """
    with open(wordfile, "r", encoding="utf-8") as file:
        text = file.read()
        words = text.split()
        # remove duplicates but maintain the order
        distinct_words = {word.strip(string.punctuation): None for word in words}
    return list(distinct_words)

def callAndSave(latencies, keyword):
    """Calls the client method to make a request with the given keyword and appends the latency of the request to the given list.

    Args:
        latencies (list): A list of measured latencies of the different requests
        keyword (str): The keyword which is used for the request
    """
    latencies.append((makeRequest(keyword, "Mozart.txt"))[1])

def createThreads(threads, keywords, nr_requests, latencies):
    """Creates a thread for every request that will be sent at the current rate.

    Args:
        threads (list): A list of threads to start and join them later
        keywords (list): A list of keywords to be used for the requests
        nr_requests (int): The number of threads to be created, i.e. requests to be made
        latencies (list): A list of measured latencies of the different requests
    """
    for i in range(nr_requests):
        threads.append(threading.Thread(target=callAndSave, args=(latencies, keywords[i])))

def main(rates = [50.0, 70.0, 90.0, 110.0, 130.0], nr_trials = 2, nr_requests = 500, wordfile = "words.txt", shuffle = False, no_plot = False):
    """Main function that uses the helper functions to measure and plot the execution latency of the word count service. Each of the given rates is applied for 'nr_trials' rounds of 'nr_requests' requests. The mean and 99%ile latencies are computed and plotted for each rate separately.

    Args:
        rates (list): A list of rates at which the requests are sent
        nr_trials (int): The number of trials per rate for which consecutive requests are sent
        nr_requests (int): The number of consecutive requests sent per trial
    """
    assert all([rate > 0.0 for rate in rates]), "The rates must be > 0.0!"
    assert nr_trials > 0, "The number of trials must be > 0!"
    assert nr_requests > 0, "The number of requests must be > 0!"

    avg_latencies = [0.0] * len(rates)
    tail_latencies = [0.0] * len(rates)

    all_keywords = getWordList(wordfile)
    if shuffle:
        random.shuffle(all_keywords)
    curr_index = 0
    
    for i in range(len(rates)):

        rate = rates[i]

        curr_latencies = []

        for _ in range(nr_trials):

            print("Sending", nr_requests, "requests at rate", rate, "...")

            threads = []

            # Create all threads for the current rate
            if curr_index + nr_requests > len(all_keywords):
                print("ATTENTION: there are not enough keywords to use a different one in each request!")
                curr_index = 0
                if shuffle:
                    random.shuffle(all_keywords)
            keywords = all_keywords[curr_index:curr_index+nr_requests]
            createThreads(threads, keywords, nr_requests, curr_latencies)
            curr_index += nr_requests

            # Start each thread
            t0 = 0.0
            for t in threads:
                if not t0 == 0.0:
                    t1 = time.perf_counter() # after
                    tsleep = 1.0/rate - (t1 - t0)
                    if tsleep > 0.0:
                        time.sleep(tsleep) # wait before starting to ensure the correct rate
                t0 = time.perf_counter() # before
                t.start() # starts the thread, i.e. starts the request, but doesn't wait for the reply to return
                        
            # Wait for all threads to finish, i.e. replies from the server to return
            for t in threads:
                t.join()

        nr_measurements = len(curr_latencies)
        assert nr_measurements == (nr_requests * nr_trials)
        avg_latencies[i] = sum(curr_latencies) / nr_measurements
        tail_index = floor(0.99 * nr_measurements)
        tail_latencies[i] = sorted(curr_latencies)[tail_index]
        
    if not no_plot:
        plot(rates, avg_latencies, tail_latencies)

if __name__ == "__main__":
    # optional arguments to specify the rates, number of trials per rate, and number of requests per trial
    arg_parser = argparse.ArgumentParser()
    arg_parser.add_argument('-r', '-rates', nargs='+', type=float, dest='rates', default=[50.0, 70.0, 90.0, 110.0, 130.0], help="The rates at which requests are sent, in requests per second")
    arg_parser.add_argument('-t', '-trials', type=int, dest='nr_trials', default=2, help="The number of trials per rate")
    arg_parser.add_argument('-req', '-requests', type=int, dest='nr_requests', default=500, help="The number of requests per trial")
    arg_parser.add_argument('-w', '-words', type=str, dest='wordfile', default="words.txt", help="The file from which the words to use as keywords should be taken.")
    arg_parser.add_argument('-s', '-shuffle', dest='shuffle', action='store_true', help="Activate shuffling of the list of words to use as keywords.")
    arg_parser.add_argument('-no-plot', dest='no_plot', action='store_true', help="Disable plotting the latencies.")
    args = arg_parser.parse_args()
    main(**vars(args))
