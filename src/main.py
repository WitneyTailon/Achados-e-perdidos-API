from fastapi import FastAPI
from database import get_connection
from pydantic import BaseModel
from fastapi import HTTPException
from psycopg2.errors import ForeignKeyViolation

app = FastAPI()

@app.get("/")
def raiz():
    return {"mensagem": "API de Achados e Perdidos funcionando"}

@app.get("/categorias") #metodo para listar todas as categorias
def listar_categorias():
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("select id_categoria, nome_categoria, descricao from categoria;")
        resultado = []
        categorias = cur.fetchall()
        for c in categorias:
            resultado.append({"id" : c[0], "nome" : c[1], "descricão" : c[2]})
        cur.close()
        return {"categorias" : resultado}
    finally:
        conn.close()

@app.get("/categorias/{id_categoria}") # metodo para buscar uma categoria pelo id
def buscar_categoria(id_categoria: int):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("select id_categoria, nome_categoria, descricao from categoria where id_categoria = %s;", (id_categoria,))
        categoria = cur.fetchone()
        if categoria is None:
            raise HTTPException(status_code=404, detail="ID inexistente")
        cur.close()
        return {"id" : categoria[0], "nome" : categoria[1], "descricão" : categoria[2]}
    finally:
        conn.close()
class Categoria(BaseModel): # modelo de dados para criar uma nova categoria
    nome: str
    descricao: str

@app.post("/categorias", status_code=201) # metodo para criar uma nova categoria
def criar_categoria(categoria: Categoria):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("insert into categoria (nome_categoria, descricao) values (%s, %s) returning id_categoria;", (categoria.nome, categoria.descricao))
        id_categoria = cur.fetchone()[0]
        conn.commit()
        cur.close()
        return {"id" : id_categoria, "nome" : categoria.nome, "descricão" : categoria.descricao}
    finally:
        conn.close()

@app.put("/categorias/{id_categoria}") # metodo para atualizar uma categoria existente
def atualizar_categoria(id_categoria: int, categoria: Categoria):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("update categoria set nome_categoria = %s, descricao = %s where id_categoria = %s;", (categoria.nome, categoria.descricao, id_categoria))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="ID inexistente")
        conn.commit()
        cur.close()
        return {"id" : id_categoria, "nome" : categoria.nome, "descricão" : categoria.descricao}
    finally:
        conn.close()

@app.delete("/categorias/{id_categoria}") # metodo para deletar uma categoria existente
def deletar_categoria(id_categoria: int):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("delete from categoria where id_categoria = %s;", (id_categoria,))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="ID inexistente")
        conn.commit()
        cur.close()
        return {"mensagem" : f"Categoria com ID {id_categoria} deletada com sucesso"}
    except ForeignKeyViolation:
        conn.rollback()
        raise HTTPException(status_code=409, detail="Não é possível deletar a categoria, pois existem itens associados a ela.")
    finally:
        conn.close()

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