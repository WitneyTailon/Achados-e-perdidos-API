from typing import Optional
from fastapi import APIRouter
from pydantic import BaseModel
from fastapi import HTTPException
from psycopg2.errors import ForeignKeyViolation
from database import get_connection

router = APIRouter(prefix="/objetos", tags=["Objetos"])

class Objeto(BaseModel): # modelo de dados para criar um novo lugar
    id_categoria: int
    id_lugar: int
    nome: str
    descricao: Optional[str] = None

@router.get("") #metodo para listar todos os lugares
def listar_objetos():
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("select o.id_objeto, o.id_categoria, o.id_lugar, o.nome_objeto, o.descricao_objeto, c.nome_categoria, l.nome_lugar from objeto o join categoria c on o.id_categoria = c.id_categoria join lugar l on o.id_lugar = l.id_lugar order by o.id_objeto;")
        resultado = []
        objetos = cur.fetchall()
        for o in objetos:
            resultado.append({"id" : o[0], "id_categoria" : o[1], "id_lugar" : o[2], "nome" : o[3], "descricao" : o[4], "nome_categoria" : o[5], "nome_lugar" : o[6]})
        cur.close()
        return {"objetos" : resultado}
    finally:
        conn.close()

@router.get("/{id_objeto}") # metodo para buscar um lugar pelo id
def buscar_objeto(id_objeto: int):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("select o.id_objeto, o.id_categoria, o.id_lugar, o.nome_objeto, o.descricao_objeto, c.nome_categoria, l.nome_lugar from objeto o join categoria c on o.id_categoria = c.id_categoria join lugar l on o.id_lugar = l.id_lugar where o.id_objeto = %s;", (id_objeto,))
        objeto = cur.fetchone()
        if objeto is None:
            raise HTTPException(status_code=404, detail="ID inexistente")
        cur.close()
        return {"id" : objeto[0], "id_categoria" : objeto[1], "id_lugar" : objeto[2], "nome" : objeto[3], "descricao" : objeto[4], "nome_categoria" : objeto[5], "nome_lugar" : objeto[6]}
    finally:
        conn.close()

@router.post("", status_code=201) # metodo para criar um novo lugar
def criar_objeto(objeto: Objeto):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("insert into objeto (id_categoria, id_lugar, nome_objeto, descricao_objeto) values (%s, %s, %s, %s) returning id_objeto;", (objeto.id_categoria, objeto.id_lugar, objeto.nome, objeto.descricao))
        id_objeto = cur.fetchone()[0]
        conn.commit()
        cur.close()
        return {"id" : id_objeto, "id_categoria" : objeto.id_categoria, "id_lugar" : objeto.id_lugar, "nome" : objeto.nome, "descricao" : objeto.descricao}
    except ForeignKeyViolation:
        conn.rollback()
        raise HTTPException(status_code=422, detail="Não é possível criar o objeto, pois a categoria ou o lugar informado não existem.")
    finally:
        conn.close()

@router.put("/{id_objeto}") # metodo para atualizar um lugar existente
def atualizar_objeto(id_objeto: int, objeto: Objeto):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("update objeto set id_categoria = %s, id_lugar = %s, nome_objeto = %s, descricao_objeto = %s where id_objeto = %s;", (objeto.id_categoria, objeto.id_lugar, objeto.nome, objeto.descricao, id_objeto))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="ID inexistente")
        conn.commit()
        cur.close()
        return {"id" : id_objeto, "id_categoria" : objeto.id_categoria, "id_lugar" : objeto.id_lugar, "nome" : objeto.nome, "descricao" : objeto.descricao}
    except ForeignKeyViolation:
        conn.rollback()
        raise HTTPException(status_code=422, detail="Não é possível atualizar o objeto, pois a categoria ou o lugar informado não existem.")
    finally:
        conn.close()

@router.delete("/{id_objeto}") # metodo para deletar um lugar existente
def deletar_objeto(id_objeto: int):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("delete from objeto where id_objeto = %s;", (id_objeto,))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="ID inexistente")
        conn.commit()
        cur.close()
        return {"mensagem" : f"Objeto com ID {id_objeto} deletado com sucesso"}
    except ForeignKeyViolation:
        conn.rollback()
        raise HTTPException(status_code=409, detail="Não é possível deletar o objeto, pois existem registros associados a ele em aviso, solicitação de retirada, ou devolução.")
    finally:
        conn.close()