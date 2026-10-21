# Lab Assignment of Architecture of Distributed Systems Q1 2026-2027 - Group 40

The following gives instructions on how to run the different implemented services.

## Phase 1

There is no code in this phase.

## Phase 2

Added functionality: basic request-reply interaction between client and server

1. Start the docker containers in terminal 1

    `docker compose up --build`

2. Run a file on the client in terminal 2

    In both of the following options, terminal 2 shows the print messages of the client, while terminal 1 shows the ones of the server and the cache.

    - Send a single request

        `docker compose exec client python client.py keyword text_reference`

        Sends a single request to count the number of occurrences of `keyword` in the file located on the server under `Texts/text_reference`.

    - Send multiple requests at a certain rate and measure and plot the execution latencies

        `docker compose exec client python load_test.py [-r *rates] [-t nr_trials] [-req nr_requests] [-w wordfile] [-s] [-no-plot]`

        Sends for each rate specified in `*rates` `nr_trials` rounds of each `nr_requests` requests at that rate, while using distinct keywords from the file `wordfile` in a shuffled order if `-s` is appended or in original order otherwise. Measures the execution latency of each request and saves the plot of the average and 99th-percentile latencies per rate on the client under `plots/plot_YYYYMMDD-HHMMSS.png`, except if `-no-plot` is appended.

        Default values: `*rates = [50, 70, 90, 110, 130]`, `nr_trials = 2`, `nr_requests = 500`, `wordfile = "words.txt"`, no shuffling

3. Repeat step 2 as desired

4. Stop the docker containers in the end

    `docker compose down`

## Phase 3

Added functionality: server replicas and load balancing

1. Start the docker containers in terminal 1

    MacOS: `LB_ALGORITHM=algorithm docker compose up --build`
    Windows: `$env:LB_ALGORITHM="algorithm" docker compose up --build`

    Substitute `algorithm` with the desired load balancing algorithm, which can be either `"least_connections"` or `"least_response_time"`.

2. Run a file on the client in terminal 2

    In both of the following options, terminal 2 shows the print messages of the client, while terminal 1 shows the ones of the three servers, the cache and the load balancer.

    - Send a single request

        `docker compose exec client python client.py keyword text_reference`

        Sends a single request to count the number of occurrences of `keyword` in the file located on the server under `Texts/text_reference`.

    - Send multiple requests at a certain rate and measure and plot the execution latencies

        `docker compose exec client python load_test.py [-r *rates] [-t nr_trials] [-req nr_requests] [-w wordfile] [-s] [-no-plot]`

        Sends for each rate specified in `*rates` `nr_trials` rounds of each `nr_requests` requests at that rate, while using distinct keywords from the file `wordfile` in a shuffled order if `-s` is appended or in original order otherwise. Measures the execution latency of each request and saves the plot of the average and 99th-percentile latencies per rate on the client under `plots/plot_YYYYMMDD-HHMMSS.png`, except if `-no-plot` is appended.

        Default values: `*rates = [50, 70, 90, 110, 130]`, `nr_trials = 2`, `nr_requests = 500`, `wordfile = "words.txt"`, no shuffling

3. Repeat step 2 as desired

4. Stop the docker containers in the end

    `docker compose down`

## Phase 4

Added functionality: fault tolerance

1. Start the docker containers in terminal 1

    MacOS: `LB_ALGORITHM=algorithm docker compose up --build`
    Windows: `$env:LB_ALGORITHM="algorithm" docker compose up --build`

    Substitute `algorithm` with the desired load balancing algorithm, which can be either `"least_connections"` or `"least_response_time"`.

2. Run a file on the client in terminal 2

    In both of the following options, terminal 2 shows the print messages of the client, while terminal 1 shows the ones of the three servers, the cache and the load balancer.

    - Send a single request

        `docker compose exec client python client.py keyword text_reference`

        Sends a single request to count the number of occurrences of `keyword` in the file located on the server under `Texts/text_reference`.

    - Send multiple requests at a certain rate and measure and plot the execution latencies

        `docker compose exec client python load_test.py [-r *rates] [-t nr_trials] [-req nr_requests] [-w wordfile] [-s] [-no-plot]`

        Sends for each rate specified in `*rates` `nr_trials` rounds of each `nr_requests` requests at that rate, while using distinct keywords from the file `wordfile` in a shuffled order if `-s` is appended or in original order otherwise. Measures the execution latency of each request and saves the plot of the average and 99th-percentile latencies per rate on the client under `plots/plot_YYYYMMDD-HHMMSS.png`, except if `-no-plot` is appended.

        Default values: `*rates = [50, 70, 90, 110, 130]`, `nr_trials = 2`, `nr_requests = 500`, `wordfile = "words.txt"`, no shuffling

3. Stop or start a server in terminal 3

    - Stop a server

        `docker stop server`

        Stops the container `server` which can then no longer be reached.
    
    - Start a server

        `docker start server`

        Starts the container `server` which can then again be reached.
    
4. Repeat steps 2 and 3 as desired

5. Stop the docker containers in the end

    `docker compose down`
