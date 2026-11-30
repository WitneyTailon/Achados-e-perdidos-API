from typing import Optional
from fastapi import APIRouter
from pydantic import BaseModel
from fastapi import HTTPException
from psycopg2.errors import ForeignKeyViolation
from database import get_connection

router = APIRouter(prefix="/lugares", tags=["Lugares"])

class Lugar(BaseModel): # modelo de dados para criar um novo lugar
    nome: str
    bloco: Optional[int] = None
    andar: Optional[int] = None
    sala: Optional[int] = None
    descricao: Optional[str] = None

@router.get("") #metodo para listar todos as lugares
def listar_lugares():
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("select id_lugar, nome_lugar, bloco, andar, sala, descricao_lugar from lugar order by id_lugar;")
        resultado = []
        lugares = cur.fetchall()
        for c in lugares:
            resultado.append({"id" : c[0], "nome" : c[1], "bloco" : c[2], "andar" : c[3], "sala" : c[4], "descricao" : c[5]})
        cur.close()
        return {"lugares" : resultado}
    finally:
        conn.close()

@router.get("/{id_lugar}") # metodo para buscar um lugar pelo id
def buscar_lugar(id_lugar: int):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("select id_lugar, nome_lugar, bloco, andar, sala, descricao_lugar from lugar where id_lugar = %s;", (id_lugar,))
        lugar = cur.fetchone()
        if lugar is None:
            raise HTTPException(status_code=404, detail="ID inexistente")
        cur.close()
        return {"id" : lugar[0], "nome" : lugar[1], "bloco" : lugar[2], "andar" : lugar[3], "sala" : lugar[4], "descricao" : lugar[5]}
    finally:
        conn.close()

@router.post("", status_code=201) # metodo para criar um novo lugar
def criar_lugar(lugar: Lugar):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("insert into lugar (nome_lugar, bloco, andar, sala, descricao_lugar) values (%s, %s, %s, %s, %s) returning id_lugar;", (lugar.nome, lugar.bloco, lugar.andar, lugar.sala, lugar.descricao))
        id_lugar = cur.fetchone()[0]
        conn.commit()
        cur.close()
        return {"id" : id_lugar, "nome" : lugar.nome, "bloco" : lugar.bloco, "andar" : lugar.andar, "sala" : lugar.sala, "descricao" : lugar.descricao}
    finally:
        conn.close()

@router.put("/{id_lugar}") # metodo para atualizar um lugar existente
def atualizar_lugar(id_lugar: int, lugar: Lugar):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("update lugar set nome_lugar = %s, bloco = %s, andar = %s, sala = %s, descricao_lugar = %s where id_lugar = %s;", (lugar.nome, lugar.bloco, lugar.andar, lugar.sala, lugar.descricao, id_lugar))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="ID inexistente")
        conn.commit()
        cur.close()
        return {"id" : id_lugar, "nome" : lugar.nome, "bloco" : lugar.bloco, "andar" : lugar.andar, "sala" : lugar.sala, "descricao" : lugar.descricao}
    finally:
        conn.close()

@router.delete("/{id_lugar}") # metodo para deletar um lugar existente
def deletar_lugar(id_lugar: int):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("delete from lugar where id_lugar = %s;", (id_lugar,))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="ID inexistente")
        conn.commit()
        cur.close()
        return {"mensagem" : f"Lugar com ID {id_lugar} deletado com sucesso"}
    except ForeignKeyViolation:
        conn.rollback()
        raise HTTPException(status_code=409, detail="Não é possível deletar o lugar, pois existem objetos associados a ele.")
    finally:
        conn.close()