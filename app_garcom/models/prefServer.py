from dataclasses import dataclass

from models.dataclassModel import DataclassModel


@dataclass
class prefServer(DataclassModel):
    SERVER: str
    PORT: int
    PORT_MYSQL: int = 3306
    # Default pra nao quebrar cfg/prefServer.json existentes que ainda
    # nao tem esse campo.
    PROTOCOL: str = "http"
