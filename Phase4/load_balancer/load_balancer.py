import asyncio
import sys
import time 
from time import perf_counter

algorithm = sys.argv[1]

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
	if not [server for server in servers if server not in dead_servers]:
		return "error"

	result = min({server: active_connections[server] for server in active_connections if server not in dead_servers}, key=active_connections.get)
	return result

def server_with_least_response_time():
	if not [server for server in servers if server not in dead_servers]:
		return "error"

	unmeasured_servers = [
		server for server in servers
		if response_times[server] is None and server not in dead_servers
	]

	if unmeasured_servers:
		return min({server: unmeasured_servers[server] for server in active_connections if server not in dead_servers}, key=active_connections.get)

	return min(
		{server: response_times[server] for server in active_connections if server not in dead_servers},
		key=lambda server: (
			response_times[server] * (active_connections[server] + 1),
			active_connections[server]
		)
	)

async def handle_client(client_reader, client_writer):
	connection_successful = False
	while not connection_successful:
		if algorithm == "least_connections":
			chosen_server = server_with_least_connections()
			active_connections[chosen_server] += 1
			print("Selected", chosen_server, "| Active connections:", active_connections)
		elif algorithm == "least_response_time":
			chosen_server = server_with_least_response_time()
			active_connections[chosen_server] += 1

		if chosen_server == "error":
			await asyncio.sleep(5)
		else:
			try:
				print("Attempting connection to", chosen_server)
				server_reader, server_writer = await asyncio.wait_for(asyncio.open_connection(chosen_server, 12345), timeout = 5)
			except OSError:
				dead_servers.add(chosen_server)
				active_connections[chosen_server] -= 1
				print("Connection failed, adding", chosen_server, "to list of dead servers.")
			else:
				connection_successful = True
				print("Connection successful, continuing.")

	print("Forwarding to", chosen_server)
	if algorithm == "least_response_time":
		start = perf_counter()

	await asyncio.gather(
	forward(client_reader, server_writer),
	forward(server_reader, client_writer))
	if algorithm == "least_response_time":
		end = perf_counter()
		curr_response_time = (end - start) * 1000
        response_times[chosen_server] = curr_response_time if response_times[chosen_server] is None else curr_response_time * 0.1 + response_times[chosen_server] * 0.9
		active_connections[chosen_server] -= 1

		print(
			"Finished", chosen_server,
			"| Response time:", response_times[chosen_server],
			"| Active connections:", active_connections
		)

	if algorithm == "least_connections":
		active_connections[chosen_server] -= 1
		print("Finished", chosen_server, "| Active connections:", active_connections)   

async def heartbeat():
	while True:
		if dead_servers:
			for server in dead_servers.copy():
				try:
					reader, writer = await asyncio.wait_for(asyncio.open_connection(server, 12345), timeout = 5)
					writer.close()
					await writer.wait_closed()
					dead_servers.discard(server)
				except OSError:
					pass
		else:
			await asyncio.sleep(5)

async def main():
	proxy = await asyncio.start_server(
		handle_client,
		"0.0.0.0",
		8888
	)
	print("Load balancer is listening on port 8888")

	async with proxy:
		await asyncio.gather(proxy.serve_forever(), heartbeat())

asyncio.run(main())