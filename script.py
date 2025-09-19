import asyncio, telnetlib3, logging
import functools
import time
from typing import Callable, Any, NamedTuple
from telnetlib3 import TelnetWriter, TelnetReader


class OSPFNetwork(NamedTuple):
    ip: str
    wildcard: str


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)

# Make sure it matches your GNS3 ports
ROUTER_PORTS = {
    "R1": 5005,
    "R2": 5006,
    "R3": 5007,
}

ROUTERS = {
    "R1": {
        "interfaces": {
            "g0/0": ["192.168.122.250", "255.255.255.0"],  # TO NAT1
            "g2/0": ["203.0.113.6", "255.255.255.252"],  # TO R2
            "g3/0": ["203.0.113.2", "255.255.255.252"],  # TO R3
        },
        "default_gateway": "192.168.122.1",
        "ospf": {
            "passive_interfaces": ["g0/0"],
            "networks": [
                OSPFNetwork(ip="203.0.113.4", wildcard="0.0.0.3"),
                OSPFNetwork(ip="203.0.113.0", wildcard="0.0.0.3"),
                OSPFNetwork(ip="192.168.122.0", wildcard="0.0.0.255"),
            ],
            "populate_gateway": True,
        },
    },
    "R2": {
        "interfaces": {
            "g0/0": ["203.0.113.5", "255.255.255.252"],  # TO R1
            "g2/0": ["10.0.1.252", "255.255.255.0"],  # TO DSW1
        },
        "ospf": {
            "passive_interfaces": ["g2/0"],
            "networks": [
                OSPFNetwork(ip="10.0.1.0", wildcard="0.0.0.3"),
                OSPFNetwork(ip="203.0.113.4", wildcard="0.0.0.3"),
            ],
            "populate_gateway": False,
        },
        "hsrp": {
            "priority": 50,
            "interface": "g2/0",
        },
    },
    "R3": {
        "interfaces": {
            "g0/0": ["203.0.113.1", "255.255.255.252"],  # TO R1
            "g2/0": ["10.0.1.253", "255.255.255.0"],  # TO DSW2
        },
        "ospf": {
            "passive_interfaces": ["g2/0"],
            "networks": [
                OSPFNetwork(ip="10.0.1.0", wildcard="0.0.0.3"),
                OSPFNetwork(ip="203.0.113.0", wildcard="0.0.0.3"),
            ],
            "populate_gateway": False,
        },
        "hsrp": {
            "priority": 200,
            "interface": "g2/0",
        },
    },
}

# Make sure it matches your GNS3 ports
PC_PORTS = {
    "PC1": 5021,
    "PC2": 5020,
}

PCS = {
    "PC1": {
        "interfaces": {
            "eth0": ["10.0.1.1", "/24"],
        },
        "default_route": "10.0.1.254",  # Virtual IP
    },
    "PC2": {
        "interfaces": {
            "eth0": ["10.0.1.2", "/24"],
        },
        "default_route": "10.0.1.254",  # Virtual IP
    },
}


def async_timed():
    def wrapper(func: Callable) -> Callable:
        @functools.wraps(func)
        async def wrapped(*args: Any, **kwargs: Any) -> Any:
            logging.warning(f"Running {func} with {args}, {kwargs}")
            start = time.time()
            try:
                return await func(*args, **kwargs)
            finally:
                end = time.time()
                total = end - start
                logging.warning(f"{func} took {total:.4f} seconds")

        return wrapped

    return wrapper


async def set_interface_ip(
    writer,
    interface: str,
    ip: str,
    mask: str,
) -> None:
    writer.write(f"interface {interface}\r\n")
    writer.write(f"ip address {ip} {mask}\r\n")
    writer.write("no shutdown\r\n")
    writer.write("exit\r\n")
    logging.info(f"Configured {interface} with {ip} {mask}")


async def configure_router_default_gateway(
    reader: TelnetReader,
    writer: TelnetWriter,
    next_hop: str,
):
    writer.write(f"ip route 0.0.0.0 0.0.0.0 {next_hop}\r\n")


async def configure_router(
    reader: TelnetReader,
    writer: TelnetWriter,
    router_name: str,
) -> None:
    if router_name not in ROUTERS:
        raise ValueError(f"Unknown router: {router_name}")
    writer.write("\r\n")
    writer.write("enable\r\n")
    writer.write("conf t\r\n")
    for interface, (ip, mask) in ROUTERS[router_name]["interfaces"].items():
        await set_interface_ip(writer, interface, ip, mask)
    if ROUTERS[router_name].get("default_gateway"):
        await configure_router_default_gateway(
            reader,
            writer,
            ROUTERS[router_name]["default_gateway"],
        )
    if ROUTERS[router_name].get("ospf"):
        await configure_ospf(
            reader,
            writer,
            process_id=1,
            area=0,
            passive_interfaces=ROUTERS[router_name]["ospf"]["passive_interfaces"],
            networks=ROUTERS[router_name]["ospf"]["networks"],
            populate_gateway=ROUTERS[router_name]["ospf"]["populate_gateway"],
        )
    if ROUTERS[router_name].get("hsrp"):
        await configure_router_hsrp(
            reader,
            writer,
            interface=ROUTERS[router_name]["hsrp"]["interface"],
            group_number=1,
            virtual_ip="10.0.1.254",
            priority=ROUTERS[router_name]["hsrp"]["priority"],
            preemption=True,
        )
    writer.write("end\r\n")
    logging.warning(f"Finished configuration on {router_name}")


async def configure_router_hsrp(
    reader: TelnetReader,
    writer: TelnetWriter,
    interface: str,
    group_number: int,
    virtual_ip: str,
    priority: int | None = None,
    preemption: bool = False,
):
    writer.write("\r\n")
    writer.write(f"interface {interface}\r\n")
    writer.write("standby version 2\r\n")
    if priority:
        writer.write(f"standby {group_number} priority {priority}\r\n")
    if preemption:
        writer.write(f"standby {group_number} preempt\r\n")
    writer.write(f"standby {group_number} ip {virtual_ip}\r\n")
    logging.warning(
        f"Configured HSRP interface:{interface} with group number:{group_number}, vip:{virtual_ip}"
    )
    writer.write("exit\r\n")


async def configure_ospf(
    reader: TelnetReader,
    writer: TelnetWriter,
    process_id: int,
    area: int,
    networks: list[OSPFNetwork],
    populate_gateway: bool,
    passive_interfaces: list[str] | None = None,
):
    writer.write("\r\n")
    writer.write(f"router ospf {process_id}\r\n")
    if passive_interfaces:
        for interface in passive_interfaces:
            writer.write(f"passive-interface {interface}\r\n")
            logging.warning(f"Passive interface {interface} configured")
    for network in networks:
        writer.write(f"network {network.ip} {network.wildcard} area {area}\r\n")
        logging.warning(f"Network {network.ip} {network.wildcard} configured")
    if populate_gateway:
        writer.write(f"default-information originate\r\n")
        logging.warning(f"Default gateway advertised")
    writer.write("exit\r\n")


async def configure_host(
    reader: TelnetReader,
    writer: TelnetWriter,
    pc_name: str,
) -> None:
    if pc_name not in PCS:
        raise ValueError(f"Unknown PC: {pc_name}")
    ip, mask = PCS[pc_name]["interfaces"]["eth0"]
    default_route = PCS[pc_name]["default_route"]
    writer.write("\r\n")
    writer.write(f"ip address add {ip}{mask} dev eth0\r\n")
    writer.write("\r\n")
    logging.info(f"Configured {pc_name} with IP: {ip} MASK: {mask}")
    writer.write(f"ip route add default via {default_route}\r\n")
    writer.write("\r\n")
    logging.info(f"Configured {pc_name} with default route: {default_route}")


async def open_connection(
    router_name: str,
    host: str,
    port: int,
) -> None:
    reader, writer = await telnetlib3.open_connection(
        host=host,
        port=port,
    )
    logging.info(f"Connected to {writer.get_extra_info('peername')}")
    await configure_router(
        reader,
        writer,
        router_name,
    )
    await writer.drain()


async def open_host_connection(
    pc_name: str,
    host: str,
    port: int,
) -> None:
    reader, writer = await telnetlib3.open_connection(
        host=host,
        port=port,
    )
    logging.info(f"Connected to {writer.get_extra_info('peername')}")
    await configure_host(reader, writer, pc_name)
    await writer.drain()


@async_timed()
async def main() -> None:
    tasks_routers = [
        asyncio.create_task(
            open_connection(
                router_name=name,
                host="127.0.0.1",
                port=port,
            )
        )
        for name, port in ROUTER_PORTS.items()
    ]
    tasks_pc = [
        asyncio.create_task(
            open_host_connection(
                pc_name=name,
                host="127.0.0.1",
                port=port,
            )
        )
        for name, port in PC_PORTS.items()
    ]
    await asyncio.gather(*tasks_routers)
    await asyncio.gather(*tasks_pc)
    logging.warning("------All done------")


if __name__ == "__main__":
    loop = asyncio.get_event_loop()
    loop.run_until_complete(main())
