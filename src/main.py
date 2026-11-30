from fastapi import FastAPI
from database import get_connection
from routers import categoria, lugar, curso, cargo

app = FastAPI()
app.include_router(categoria.router)
app.include_router(lugar.router)
app.include_router(curso.router)
app.include_router(cargo.router)

@app.get("/")
def raiz():
    return {"mensagem": "API de Achados e Perdidos funcionando."}