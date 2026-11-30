"""
DANFE (PDF) da NF-e 55 de venda, via BrazilFiscalReport
(https://pypi.org/project/BrazilFiscalReport/) -- substitui o gerador
caseiro que existia (Zeus/danfeNFe55Print.py, desenho via GDI/win32ui na
impressora virtual "Microsoft Print to PDF"), que saía com sobreposição de
texto em nomes/razões sociais reais.

BrazilFiscalReport.danfe.Danfe já sabe ler o XML AUTORIZADO completo
(nfeProc: <NFe> assinada + <protNFe> da SEFAZ) e desenhar o DANFE oficial
-- é exatamente o formato que NFCeZeus._protocoloParaResultado() monta em
resultado['xmlAutorizado'].
"""
from brazilfiscalreport.danfe import Danfe


def geraDanfeNFe55(xmlAutorizado: str, caminhoPdf: str) -> str:
    Danfe(xml=xmlAutorizado).output(caminhoPdf)
    return caminhoPdf
