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
		# wait for up to 100 bytes (other clients are served meanwhile)
		data = await reader.read(100)
		# empty data: the other side closed the connection
		if not data:
			break
		# pass the same bytes on to the other side
		writer.write(data)  
		await writer.drain() 
	# close the other side too, so it knows the connection has ended
	writer.close()
	await writer.wait_closed()
# server names (container names in docker-compose.yml)
servers = ["server1", "server2", "server3"]
# number of requests each server is handling right now
active_connections = {
	"server1": 0,
	"server2": 0,
	"server3": 0
}
# average response time of each server in ms (None = not measured yet)
response_times = {
	"server1": None,
	"server2": None,
	"server3": None
}
# servers that are currently down
dead_servers = set()

def server_with_least_connections():
	# all servers are down: no server can be chosen
	if len(dead_servers) == len(servers):
		return "error"
    # only look at servers that are not in dead_servers,
	# and choose the one with the fewest active_connections (on a tie: the first one)
	result = min({server: active_connections[server] for server in active_connections if server not in dead_servers}, key=active_connections.get)
	return result

def server_with_least_response_time():
	# all servers are down: no server can be chosen
	if len(dead_servers) == len(servers):
		return "error"
    # alive servers that have not been measured yet
	unmeasured_servers = [
		server for server in servers
		if response_times[server] is None and server not in dead_servers
	]
    # measure every server first: choose the unmeasured server with the fewest active_connections
	if unmeasured_servers:
		return min([server for server in unmeasured_servers], key=active_connections.get)
    # for every alive server compute response_times[server] * (active_connections[server] + 1)
	# and choose the smallest; on a tie, the one with fewer active_connections
	return min(
		{server: response_times[server] for server in active_connections if server not in dead_servers},
		key=lambda server: (
			response_times[server] * (active_connections[server] + 1),
			active_connections[server]
		)
	)

# called every time a client sends a request
async def handle_client(client_reader, client_writer):
	print("New request received")
	# keep trying until the load balancer is connected to a working server
	connection_successful = False
	while not connection_successful:
		# choose a server with the selected algorithm
		if algorithm == "least_connections":
			chosen_server = server_with_least_connections()
		elif algorithm == "least_response_time":
			chosen_server = server_with_least_response_time()
			# count the request for the chosen server right away
		
        # no server is alive: wait 5 seconds and try again
		if chosen_server == "error":
			print("All servers down. Trying again...")
			await asyncio.sleep(5)
		else:
			active_connections[chosen_server] += 1
			print(f"Selected {chosen_server}: {list(active_connections.values())}")
			try:
				# connect to the chosen server (port 12345), wait at most 5 seconds
				print("Attempting connection to", chosen_server)
				server_reader, server_writer = await asyncio.wait_for(asyncio.open_connection(chosen_server, 12345), timeout = 5)
			except OSError:
				# connection failed: mark the server as dead, remove the request from it,
				# and the while loop chooses another server	
				dead_servers.add(chosen_server)
				active_connections[chosen_server] -= 1
				print("Connection failed, adding", chosen_server, "to list of dead servers.", list(active_connections.values()))
			else:
				# connected: leave the while loop
				connection_successful = True
				print("Connection successful, continuing.")

	print("Forwarding to", chosen_server)
	# (least response time only) start the timer
	if algorithm == "least_response_time":
		start = perf_counter()
		# at the same time: read the request from the client and write it to the server,
	# and read the reply from the server and write it to the client

	await asyncio.gather(
	forward(client_reader, server_writer), # forward request from client to server
	forward(server_reader, client_writer)) # forward reply from server to client
    # (least response time only) stop the timer and update the average response time:
	# first measurement -> keep it, otherwise 10% new + 90% old
	if algorithm == "least_response_time":
		end = perf_counter()
		curr_response_time = (end - start) * 1000
		response_times[chosen_server] = curr_response_time if response_times[chosen_server] is None else curr_response_time * 0.1 + response_times[chosen_server] * 0.9
		print(f"Response time of {chosen_server} updated: {list(response_times.values())}")
    # request finished: one active connection less
	active_connections[chosen_server] -= 1
	print(f"Finished {chosen_server}, connection closed: {list(active_connections.values())}")

# checks which servers are reachable and which are not
async def heartbeat():
	while True:
		# check every 5 seconds
		await asyncio.sleep(5)
		for server in servers.copy():
			try:# try to connect to the server and close the connection right away
			
				reader, writer = await asyncio.wait_for(asyncio.open_connection(server, 12345), timeout = 5)
				writer.close()
				await writer.wait_closed()
				# the server answered: remove it from dead_servers (if it was there)
				dead_servers.discard(server)
				print("server", server, "is OK")
			except OSError:
				# the server did not answer: add it to dead_servers
				dead_servers.add(server)
				print(server, "is DOWN")

# Start the load balancer on port 8888
async def main():
	# wait for clients on port 8888; for every client, handle_client is called
	proxy = await asyncio.start_server(
		handle_client,
		"0.0.0.0",
		8888
	)
	print("Load balancer is listening on port 8888")
	print("Load balancer is running with algorithm", algorithm)
    # run the load balancer and the heartbeat at the same time, forever
	async with proxy:
		await asyncio.gather(proxy.serve_forever(), heartbeat())
# start the asyncio event loop and run main()
asyncio.run(main())
