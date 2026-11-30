from fastapi import FastAPI
import uvicorn

from routes.routePedido import router

from cfg.config import DevelopmentConfig as config

app = FastAPI(
    title='Zion Mesa Service',
    description="Micro-serviço de back-end para integração com atendimento de mesas",
    version="1.3.3",
    terms_of_service="",
    contact={
        "name": "Zion Mesa",
        "url": "https://github.com/caiorodro/zion-mesa"
    },
    license_info={
        "name": "Zion Atendimento de mesa",
        "url": "https://github.com/caiorodro/zion-mesa"
    }
)

app.include_router(router)

if __name__ == "__main__":

    uvicorn.run(
        "main:app", 
        host=config.URL_SERVER, 
        port=config.PORT_SERVER
        )
