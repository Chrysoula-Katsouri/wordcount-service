import asyncio
import sys
import time 
from time import perf_counter

valid_algorithms = ["least_connections", "least_response_time"]
algorithm = sys.argv[1] if sys.argv[1] in valid_algorithms else valid_algorithms[0]

# forward message from reader to writer
async def forward(reader, writer): # general function for forwarding
	while True:
		data = await reader.read(100)

		if not data:
			break

		writer.write(data)  
		await writer.drain() 
	writer.close()
	await writer.wait_closed()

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
dead_servers = set()

def server_with_least_connections():
	if len(dead_servers) == len(servers):
		return "error"

	result = min({server: active_connections[server] for server in active_connections if server not in dead_servers}, key=active_connections.get)
	return result

def server_with_least_response_time():
	if len(dead_servers) == len(servers):
		return "error"

	unmeasured_servers = [
		server for server in servers
		if response_times[server] is None and server not in dead_servers
	]

	if unmeasured_servers:
		return min([server for server in unmeasured_servers], key=active_connections.get)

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
	connection_successful = False
	while not connection_successful:
		if algorithm == "least_connections":
			chosen_server = server_with_least_connections()
			# active_connections[chosen_server] += 1
			# print("Selected", chosen_server, "| Active connections:", active_connections)
		elif algorithm == "least_response_time":
			chosen_server = server_with_least_response_time()
			# active_connections[chosen_server] += 1
		active_connections[chosen_server] += 1
		print(f"Selected {chosen_server}: {list(active_connections.values())}")

		if chosen_server == "error":
			await asyncio.sleep(5)
		else:
			try:
				print("Attempting connection to", chosen_server)
				server_reader, server_writer = await asyncio.wait_for(asyncio.open_connection(chosen_server, 12345), timeout = 5)
			except OSError:
				dead_servers.add(chosen_server)
				active_connections[chosen_server] -= 1
				print("Connection failed, adding", chosen_server, "to list of dead servers.", list(active_connections.values()))
			else:
				connection_successful = True
				print("Connection successful, continuing.")

	print("Forwarding to", chosen_server)
	if algorithm == "least_response_time":
		start = perf_counter()

	await asyncio.gather(
	forward(client_reader, server_writer), # forward request from client to server
	forward(server_reader, client_writer)) # forward reply from server to client

	if algorithm == "least_response_time":
		end = perf_counter()
		curr_response_time = (end - start) * 1000
		response_times[chosen_server] = curr_response_time if response_times[chosen_server] is None else curr_response_time * 0.1 + response_times[chosen_server] * 0.9
		print(f"Response time of {chosen_server} updated: {list(response_times.values())}")
		# active_connections[chosen_server] -= 1

		# print(
		# 	"Finished", chosen_server,
		# 	"| Response time:", response_times[chosen_server],
		# 	"| Active connections:", active_connections
		# )

	# if algorithm == "least_connections":
	# 	active_connections[chosen_server] -= 1
	# 	print("Finished", chosen_server, "| Active connections:", active_connections)   

	active_connections[chosen_server] -= 1
	print(f"Finished {chosen_server}, connection closed: {list(active_connections.values())}")

async def heartbeat():
	while True:
		await asyncio.sleep(5)
		for server in servers.copy():
			try:
				reader, writer = await asyncio.wait_for(asyncio.open_connection(server, 12345), timeout = 5)
				writer.close()
				await writer.wait_closed()
				dead_servers.discard(server)
				print("server", server, "is OK")
			except OSError:
				dead_servers.add(server)
				print(server, "is DOWN")

async def main():
	proxy = await asyncio.start_server(
		handle_client,
		"0.0.0.0",
		8888
	)
	print("Load balancer is listening on port 8888")
	print("Load balancer is running with algorithm", algorithm)

	async with proxy:
		await asyncio.gather(proxy.serve_forever(), heartbeat())

asyncio.run(main())