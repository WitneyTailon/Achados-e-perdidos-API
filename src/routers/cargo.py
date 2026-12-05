from typing import Optional
from fastapi import APIRouter, HTTPException, Path
from pydantic import BaseModel, Field
from psycopg2.errors import ForeignKeyViolation
from database import get_connection

router = APIRouter(prefix="/cargos", tags=["Cargos"])


class Cargo(BaseModel):
    nome: str = Field(min_length=2, max_length=100, examples=["Técnico em Tecnologia da Informação"])

class CargoPatch(BaseModel):
    nome: Optional[str] = Field(default=None, min_length=2, max_length=100, examples=["Analista de Sistemas"])

@router.get("") # metodo para listar todos os cargos
def listar_cargos():
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("select id_cargo, nome_cargo from cargo order by id_cargo;")
        resultado = []
        cargos = cur.fetchall()
        for c in cargos:
            resultado.append({"id" : c[0], "nome" : c[1]})
        cur.close()
        return {"cargos" : resultado}
    finally:
        conn.close()

@router.get("/{id_cargo}") # metodo para buscar um cargo pelo id
def buscar_cargo(id_cargo: int = Path(gt=0)):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("select id_cargo, nome_cargo from cargo where id_cargo = %s;", (id_cargo,))
        cargo = cur.fetchone()
        cur.close()
        if cargo is None:
            raise HTTPException(status_code=404, detail="ID inexistente")
        return {"id" : cargo[0], "nome" : cargo[1]}
    finally:
        conn.close()

@router.post("", status_code=201) # metodo para criar um novo cargo
def criar_cargo(cargo: Cargo):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("insert into cargo (nome_cargo) values (%s) returning id_cargo;", (cargo.nome,))
        id_cargo = cur.fetchone()[0]
        conn.commit()
        cur.close()
        return {"id" : id_cargo, "nome" : cargo.nome}
    finally:
        conn.close()

@router.put("/{id_cargo}") # metodo para atualizar um cargo existente
def atualizar_cargo(cargo: Cargo, id_cargo: int = Path(gt=0)):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("update cargo set nome_cargo = %s where id_cargo = %s;", (cargo.nome, id_cargo))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="ID inexistente")
        conn.commit()
        cur.close()
        return {"id" : id_cargo, "nome" : cargo.nome}
    finally:
        conn.close()

@router.patch("/{id_cargo}") # metodo para atualizar parcialmente um cargo
def atualizar_parcial_cargo(cargo: CargoPatch, id_cargo: int = Path(gt=0)):
    COLUNAS = {"nome": "nome_cargo"}
    dados = cargo.model_dump(exclude_unset=True)

    if not dados:
        raise HTTPException(status_code=422, detail="Informe pelo menos um campo para atualizar.")
    if "nome" in dados and dados["nome"] is None:
        raise HTTPException(status_code=422, detail="O campo nome não pode ser nulo.")

    set_clause = ", ".join(f"{COLUNAS[campo]} = %s" for campo in dados)
    valores = list(dados.values()) + [id_cargo]

    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(f"update cargo set {set_clause} where id_cargo = %s returning id_cargo, nome_cargo;", valores)
        c = cur.fetchone()
        if c is None:
            raise HTTPException(status_code=404, detail="ID inexistente")
        conn.commit()
        cur.close()
        return {"id" : c[0], "nome" : c[1]}
    finally:
        conn.close()

@router.delete("/{id_cargo}") # metodo para deletar um cargo existente
def deletar_cargo(id_cargo: int = Path(gt=0)):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("delete from cargo where id_cargo = %s;", (id_cargo,))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="ID inexistente")
        conn.commit()
        cur.close()
        return {"mensagem" : f"Cargo com ID {id_cargo} deletado com sucesso"}
    except ForeignKeyViolation:
        conn.rollback()
        raise HTTPException(status_code=409, detail="Não é possível deletar o cargo, pois existem funcionários associados a ele.")
    finally:
        conn.close()