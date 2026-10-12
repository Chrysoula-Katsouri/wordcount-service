


import asyncio
import sys
import time 
from time import perf_counter

algorithm = sys.argv[1]


async def forward(reader, writer): #general function for forwardning
    while True:
        data = await reader.read(100)

        if not data:
            break

        writer.write(data)  
        await writer.drain() 
    writer.close()
    

servers = ["server1", "server2", "server3"]
active_connections = {
    "server1": 0,
    "server2": 0,
    "server3": 0
}
response_times = {
    "server1": None,
    "server2": None,
    "server3": None
}
def server_with_least_connections():
    result = min(active_connections, key=active_connections.get)
    return result
def server_with_least_response_time():
    unmeasured_servers = [
        server for server in servers
        if response_times[server] is None
    ]

    if unmeasured_servers:
        return min(unmeasured_servers, key=active_connections.get)

    return min(
        response_times,
        key=lambda server: (
            response_times[server] * (active_connections[server] + 1),
            active_connections[server]
        )
    )
    
async def handle_client(client_reader, client_writer):
    
    
    if algorithm == "least_connections":
        chosen_server = server_with_least_connections()
        active_connections[chosen_server] += 1
        print("Selected", chosen_server, "| Active connections:", active_connections)
    
    elif algorithm == "least_response_time":
        
        chosen_server = server_with_least_response_time()
        active_connections[chosen_server] += 1
        
    

    server_reader, server_writer = await asyncio.open_connection(
    chosen_server, 12345
    )

    print("Forwarding to", chosen_server)
    if algorithm == "least_response_time":
        start = perf_counter()

    await asyncio.gather(
    forward(client_reader, server_writer),
    forward(server_reader, client_writer))
    if algorithm == "least_response_time":
        end = perf_counter()
        response_times[chosen_server] = (end - start) * 1000
        active_connections[chosen_server] -= 1

        print(
        "Finished", chosen_server,
        "| Response time:", response_times[chosen_server],
        "| Active connections:", active_connections
        )

    if algorithm == "least_connections":
        active_connections[chosen_server] -= 1
        print("Finished", chosen_server, "| Active connections:", active_connections)   

    


async def main():
    proxy = await asyncio.start_server(
        handle_client,
        "0.0.0.0",
        8888
    )
    print("Load balancer is listening on port 8888")

    async with proxy:
        await proxy.serve_forever()




asyncio.run(main())


