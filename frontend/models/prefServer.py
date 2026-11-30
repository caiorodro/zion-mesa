from dataclasses import dataclass

@dataclass
class prefServer:
    SERVER: str
    PORT: int
    PORT_MYSQL: int
    PROTOCOL: str = 'http'