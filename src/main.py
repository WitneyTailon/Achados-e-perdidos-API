from fastapi import FastAPI
from database import get_connection

app = FastAPI()

@app.get("/")
def raiz():
    return {"mensagem": "API de Achados e Perdidos funcionando"}

@app.get("/teste-banco")
def teste_banco():
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT version();")
        versao = cur.fetchone()[0]
        cur.close()
        return {"versao": versao}
    finally:
        conn.close()