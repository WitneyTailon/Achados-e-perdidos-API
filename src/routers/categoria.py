from typing import Optional
from fastapi import APIRouter, HTTPException, Path
from pydantic import BaseModel, Field
from psycopg2.errors import ForeignKeyViolation
from database import get_connection

router = APIRouter(prefix="/categorias", tags=["Categorias"])

class Categoria(BaseModel):
    nome: str = Field(min_length=2, max_length=100, examples=["Eletrônicos"])
    descricao: Optional[str] = Field(default=None, max_length=255, examples=["Celulares, fones de ouvido e carregadores"])

class CategoriaPatch(BaseModel):
    nome: Optional[str] = Field(default=None, min_length=2, max_length=100, examples=["Informática"])
    descricao: Optional[str] = Field(default=None, max_length=255, examples=["Notebooks, cabos e periféricos"])

@router.get("") #metodo para listar todas as categorias
def listar_categorias():
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("select id_categoria, nome_categoria, descricao from categoria order by id_categoria;")
        resultado = []
        categorias = cur.fetchall()
        for c in categorias:
            resultado.append({"id" : c[0], "nome" : c[1], "descricao" : c[2]})
        cur.close()
        return {"categorias" : resultado}
    finally:
        conn.close()

@router.get("/{id_categoria}") # metodo para buscar uma categoria pelo id
def buscar_categoria(id_categoria: int = Path(gt=0)):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("select id_categoria, nome_categoria, descricao from categoria where id_categoria = %s;", (id_categoria,))
        categoria = cur.fetchone()
        if categoria is None:
            raise HTTPException(status_code=404, detail="ID inexistente")
        cur.close()
        return {"id" : categoria[0], "nome" : categoria[1], "descricao" : categoria[2]}
    finally:
        conn.close()

@router.post("", status_code=201) # metodo para criar uma nova categoria
def criar_categoria(categoria: Categoria):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("insert into categoria (nome_categoria, descricao) values (%s, %s) returning id_categoria;", (categoria.nome, categoria.descricao))
        id_categoria = cur.fetchone()[0]
        conn.commit()
        cur.close()
        return {"id" : id_categoria, "nome" : categoria.nome, "descricao" : categoria.descricao}
    finally:
        conn.close()

@router.put("/{id_categoria}") # metodo para atualizar uma categoria existente
def atualizar_categoria(categoria: Categoria, id_categoria: int = Path(gt=0)):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("update categoria set nome_categoria = %s, descricao = %s where id_categoria = %s;", (categoria.nome, categoria.descricao, id_categoria))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="ID inexistente")
        conn.commit()
        cur.close()
        return {"id" : id_categoria, "nome" : categoria.nome, "descricao" : categoria.descricao}
    finally:
        conn.close()

@router.patch("/{id_categoria}") # metodo para atualizar parcialmente uma categoria
def atualizar_parcial_categoria(categoria: CategoriaPatch, id_categoria: int = Path(gt=0)):
    COLUNAS = {"nome": "nome_categoria", "descricao": "descricao"}
    NOTNULL_COLUMNS = {"nome": "nome_categoria"}
    dados = categoria.model_dump(exclude_unset=True)

    if not dados:
        raise HTTPException(status_code=422, detail="Informe pelo menos um campo para atualizar.")
    for campo in NOTNULL_COLUMNS:
        if campo in dados and dados[campo] is None:
            raise HTTPException(status_code=422, detail=f"O campo {campo} não pode ser nulo.")

    set_clause = ", ".join(f"{COLUNAS[campo]} = %s" for campo in dados)
    valores = list(dados.values()) + [id_categoria]

    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(f"update categoria set {set_clause} where id_categoria = %s returning id_categoria, nome_categoria, descricao;", valores)
        c = cur.fetchone()
        if c is None:
            raise HTTPException(status_code=404, detail="ID inexistente")
        conn.commit()
        cur.close()
        return {"id" : c[0], "nome" : c[1], "descricao" : c[2]}
    finally:
        conn.close()

@router.delete("/{id_categoria}") # metodo para deletar uma categoria existente
def deletar_categoria(id_categoria: int = Path(gt=0)):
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
        raise HTTPException(status_code=409, detail="Não é possível deletar a categoria, pois existem objetos associados a ela.")
    finally:
        conn.close()