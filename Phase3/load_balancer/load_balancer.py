import asyncio
import sys
import time 
from time import perf_counter

valid_algorithms = ["least_connections", "least_response_time"]
# Choose the algorithm from the command line (default: least_connections)
algorithm = sys.argv[1] if sys.argv[1] in valid_algorithms else valid_algorithms[0]

# forward message from reader to writer
async def forward(reader, writer): # general function for forwarding
    while True:
        data = await reader.read(100)
        # Stop when the other side closes
        if not data:
            break
        # Send the data on
        writer.write(data)  
        await writer.drain() 
    writer.close()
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
def server_with_least_connections():
    return min(active_connections, key=active_connections.get)

def server_with_least_response_time():
    unmeasured_servers = [
        server for server in servers
        if response_times[server] is None
    ]
    # Try unmeasured servers first
    if unmeasured_servers:
        return min(unmeasured_servers, key=active_connections.get)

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
    server_reader, server_writer = await asyncio.open_connection(
    chosen_server, 12345
    )

    print("Forwarding to", chosen_server)
    if algorithm == "least_response_time":
        start = perf_counter()
    # Forward data in both directions at the same time
    await asyncio.gather(
    forward(client_reader, server_writer), # forward request from client to server
    forward(server_reader, client_writer)) # forward reply from server to client

    if algorithm == "least_response_time":
        end = perf_counter()
        curr_response_time = (end - start) * 1000
        response_times[chosen_server] = curr_response_time if response_times[chosen_server] is None else curr_response_time * 0.1 + response_times[chosen_server] * 0.9
        print(f"Response time of {chosen_server} updated: {list(response_times.values())}")
    # Request finished, one less open connection
    active_connections[chosen_server] -= 1
    print(f"Finished {chosen_server}, connection closed: {list(active_connections.values())}")

# Start the load balancer on port 8888
async def main():
    proxy = await asyncio.start_server(
        handle_client,
        "0.0.0.0",
        8888
    )
    print("Load balancer is listening on port 8888")
    print("Load balancer is running with algorithm", algorithm)

    async with proxy:
        await proxy.serve_forever()

asyncio.run(main())
