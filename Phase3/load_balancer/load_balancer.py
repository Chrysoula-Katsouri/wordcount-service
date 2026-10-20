import asyncio
import sys
import time 
from time import perf_counter

valid_algorithms = ["least_connections", "least_response_time"]
# Choose the algorithm from the command line (default: least_connections)
algorithm = sys.argv[1] if sys.argv[1] in valid_algorithms else valid_algorithms[0]

# forward message from reader to writer
# Copies bytes from one connection (reader) to another (writer), in one direction.
# Used twice per client: client -> server (request) and server -> client (reply)
async def forward(reader, writer): # general function for forwarding
    # Keep forwarding until the connection is closed
    while True:
        # Wait (without blocking other clients) until up to 100 bytes arrive
        data = await reader.read(100)
        # Stop when the other side closes
        if not data:
            break
        # Send the data on
        writer.write(data) 
        # Wait until the bytes have actually been sent 
        await writer.drain() 
    writer.close()
     # Wait until the connection is fully closed
    await writer.wait_closed()

# List of the available servers
servers = ["server1", "server2", "server3"]

active_connections = {
    "server1": 0,
    "server2": 0,
    "server3": 0
}

# Average response time per server (None = not measured yet)
response_times = {
    "server1": None,
    "server2": None,
    "server3": None
}

# Pick the server with the fewest open connections
# Least Connections: pick the server that is currently handling the fewest requests.
# key=active_connections.get makes min() compare the servers by their number of
# open connections instead of by their names. On a tie, the first server is chosen.
def server_with_least_connections():
    return min(active_connections, key=active_connections.get)
# Least Response Time: choose the server where a new request is expected to be answered fastest.    
def server_with_least_response_time():
    unmeasured_servers = [
        server for server in servers
        if response_times[server] is None
    ]
    # Try unmeasured servers first
    if unmeasured_servers:
        return min(unmeasured_servers, key=active_connections.get)
    # For every server, compute:
    #   response_times[server] * (active_connections[server] + 1)
    # = its average response time, multiplied by the number of requests it will have
    #   (the ones it is handling now + this new one).
    # The server with the smallest result is chosen.
    # If two servers have the same result, the one with fewer active_connections is chosen.
    return min(
        response_times,
        key=lambda server: (
            response_times[server] * (active_connections[server] + 1),
            active_connections[server]
        )
    )
    
# called every time a client sends a request
async def handle_client(client_reader, client_writer):
    
    print("New request received")
    if algorithm == "least_connections":
        chosen_server = server_with_least_connections()
    elif algorithm == "least_response_time":
        chosen_server = server_with_least_response_time()
    
    active_connections[chosen_server] += 1
    print(f"Selected {chosen_server}: {list(active_connections.values())}")
    
    # connect loadbalancer to server
    #server_reader :load balancer reads from server 
    #server_writer:load balnacer writes to server   
    server_reader, server_writer = await asyncio.open_connection(
    chosen_server, 12345
    )

    print("Forwarding to", chosen_server)
    if algorithm == "least_response_time":
        start = perf_counter()
    # Forward data in both directions at the same time
    # At the same time, the load balancer:
    #   1) reads the request from the client (client_reader) and writes it to the server (server_writer)
    #   2) reads the reply from the server (server_reader) and writes it to the client (client_writer)
    # It waits here until both are finished (connection closed).
    await asyncio.gather(
    forward(client_reader, server_writer), # forward request from client to server
    forward(server_reader, client_writer)) # forward reply from server to client

    if algorithm == "least_response_time":
        # The connection is closed: stop the timer
        end = perf_counter()
        # How long this request took on the server, in milliseconds
        curr_response_time = (end - start) * 1000
        # Update the server's average response time:
        # first measurement -> keep it as it is,
        # otherwise -> 10% new measurement + 90% old average (exponential smoothing, alpha = 0.1),
        # so that one slow request does not change the average too much
        response_times[chosen_server] = curr_response_time if response_times[chosen_server] is None else curr_response_time * 0.1 + response_times[chosen_server] * 0.9
        print(f"Response time of {chosen_server} updated: {list(response_times.values())}")
    # Request finished, one less open connection
    active_connections[chosen_server] -= 1
    print(f"Finished {chosen_server}, connection closed: {list(active_connections.values())}")

# Start the load balancer on port 8888
async def main():
    # Start the load balancer: wait for clients on port 8888 (clients connect with rpyc.connect("load_balancer", 8888)).
    # "0.0.0.0" = accept connections from any address, so the client container can reach it.
    # Every time a client connects, asyncio calls handle_client(client_reader, client_writer)
    # with the reader and writer of that client's connection.
    proxy = await asyncio.start_server(
        handle_client, # function that is called for every new client connection
        "0.0.0.0",# listen on all network addresses of the container
        8888 # port of the load balancer 
    ) 
    print("Load balancer is listening on port 8888")
    print("Load balancer is running with algorithm", algorithm)
    # Keep the load balancer running forever and accept new clients on port 8888.
    # "async with" closes the server properly when the program stops.
    async with proxy:
        await proxy.serve_forever()
# Start the program: create the asyncio event loop and run main()
asyncio.run(main())
