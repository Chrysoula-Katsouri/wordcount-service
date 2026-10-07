

#Copy
import asyncio
import random #temporaly just pick a random server


async def forward(reader, writer): #general function for forwardning
    while True:
        data = await reader.read(100)

        if not data:
            break

        writer.write(data)
        await writer.drain() 

async def handle_client(client_reader, client_writer):
    servers=["server1","server2","server3"]
    chosen_server = random.choice(servers)

    server_reader, server_writer = await asyncio.open_connection(
    chosen_server, 12345
    )

    print("Forwarding to", chosen_server)

    await asyncio.gather(
    forward(client_reader, server_writer),
    forward(server_reader, client_writer)
)
    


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


