from fastapi import FastAPI
from database import get_connection
from routers import categoria

app = FastAPI()
app.include_router(categoria.router)

@app.get("/")
def raiz():
    return {"mensagem": "API de Achados e Perdidos funcionando"}