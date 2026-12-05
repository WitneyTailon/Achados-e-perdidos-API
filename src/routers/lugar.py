from typing import Optional
from fastapi import APIRouter, HTTPException, Path
from pydantic import BaseModel, Field
from psycopg2.errors import ForeignKeyViolation
from database import get_connection

router = APIRouter(prefix="/lugares", tags=["Lugares"])

class Lugar(BaseModel):
    nome: str = Field(min_length=2, max_length=100, examples=["Laboratório de Informática"])
    bloco: Optional[int] = Field(default=None, examples=[1])
    andar: Optional[int] = Field(default=None, examples=[1])
    sala: Optional[int] = Field(default=None, examples=[2])
    descricao: Optional[str] = Field(default=None, max_length=255, examples=["Laboratório de Informática localizado no bloco 1, andar 1"])

class LugarPatch(BaseModel):
    nome: Optional[str] = Field(default=None, min_length=2, max_length=100, examples=["Biblioteca"])
    bloco: Optional[int] = Field(default=None, examples=[2])
    andar: Optional[int] = Field(default=None, examples=[1])
    sala: Optional[int] = Field(default=None, examples=[5])
    descricao: Optional[str] = Field(default=None, max_length=255, examples=["Biblioteca localizada no bloco 2, andar 1"])

@router.get("") #metodo para listar todos as lugares
def listar_lugares():
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("select id_lugar, nome_lugar, bloco, andar, sala, descricao_lugar from lugar order by id_lugar;")
        resultado = []
        lugares = cur.fetchall()
        for l in lugares:
            resultado.append({"id" : l[0], "nome" : l[1], "bloco" : l[2], "andar" : l[3], "sala" : l[4], "descricao" : l[5]})
        cur.close()
        return {"lugares" : resultado}
    finally:
        conn.close()

@router.get("/{id_lugar}") # metodo para buscar um lugar pelo id
def buscar_lugar(id_lugar: int = Path(gt=0)):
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
def atualizar_lugar(lugar: Lugar, id_lugar: int = Path(gt=0)):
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

@router.patch("/{id_lugar}") # metodo para atualizar parcialmente um lugar
def atualizar_parcial_lugar(lugar: LugarPatch, id_lugar: int = Path(gt=0)):
    COLUNAS = {"nome": "nome_lugar", "bloco": "bloco", "andar": "andar", "sala": "sala", "descricao": "descricao_lugar"}
    NOTNULL_COLUMNS = {"nome": "nome_lugar"}
    dados = lugar.model_dump(exclude_unset=True)

    if not dados:
        raise HTTPException(status_code=422, detail="Informe pelo menos um campo para atualizar.")
    for campo in NOTNULL_COLUMNS:
        if campo in dados and dados[campo] is None:
            raise HTTPException(status_code=422, detail=f"O campo {campo} não pode ser nulo.")

    set_clause = ", ".join(f"{COLUNAS[campo]} = %s" for campo in dados)
    valores = list(dados.values()) + [id_lugar]

    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(f"update lugar set {set_clause} where id_lugar = %s returning id_lugar, nome_lugar, bloco, andar, sala, descricao_lugar;", valores)
        l = cur.fetchone()
        if l is None:
            raise HTTPException(status_code=404, detail="ID inexistente")
        conn.commit()
        cur.close()
        return {"id" : l[0], "nome" : l[1], "bloco" : l[2], "andar" : l[3], "sala" : l[4], "descricao" : l[5]}
    finally:
        conn.close()

@router.delete("/{id_lugar}") # metodo para deletar um lugar existente
def deletar_lugar(id_lugar: int = Path(gt=0)):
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