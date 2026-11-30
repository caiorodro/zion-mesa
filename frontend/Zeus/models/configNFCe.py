from dataclasses import dataclass

@dataclass
class configNFCe:
    CNPJ_EMITENTE: str
    AMBIENTE: int
    PATH_CERTIFICADO: str
    VALIDADE_CERTIFICADO: str
    SENHA_CERTIFICADO: str
    IMPRESSORA: str
    SERIE_NFCE: int
    SERIE_NFE: int
    UF_EMITENTE: int
    SIGLA_UF_EMITENTE: str
    TOKEN_CSC: str
    CSC: str
    URL_ADM: str
