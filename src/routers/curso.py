from typing import Optional
from fastapi import APIRouter, HTTPException, Path
from pydantic import BaseModel, Field
from psycopg2.errors import ForeignKeyViolation
from database import get_connection

router = APIRouter(prefix="/cursos", tags=["Cursos"])

class Curso(BaseModel):
    nome: str = Field(min_length=2, max_length=150, examples=["Ciência da Computação"])
    carga_horaria: Optional[int] = Field(default=None, gt=0, examples=[3200])

class CursoPatch(BaseModel):
    nome: Optional[str] = Field(default=None, min_length=2, max_length=150, examples=["Engenharia de Software"])
    carga_horaria: Optional[int] = Field(default=None, gt=0, examples=[3600])

@router.get("") # metodo para listar todos os cursos
def listar_cursos():
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("select id_curso, nome_curso, carga_horaria from curso order by id_curso;")
        resultado = []
        cursos = cur.fetchall()
        for c in cursos:
            resultado.append({"id" : c[0], "nome" : c[1], "carga_horaria" : c[2]})
        cur.close()
        return {"cursos" : resultado}
    finally:
        conn.close()

@router.get("/{id_curso}") # metodo para buscar um curso pelo id
def buscar_curso(id_curso: int = Path(gt=0)):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("select id_curso, nome_curso, carga_horaria from curso where id_curso = %s;", (id_curso,))
        curso = cur.fetchone()
        cur.close()
        if curso is None:
            raise HTTPException(status_code=404, detail="ID inexistente")
        return {"id" : curso[0], "nome" : curso[1], "carga_horaria" : curso[2]}
    finally:
        conn.close()

@router.post("", status_code=201) # metodo para criar um novo curso
def criar_curso(curso: Curso):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("insert into curso (nome_curso, carga_horaria) values (%s, %s) returning id_curso;", (curso.nome, curso.carga_horaria))
        id_curso = cur.fetchone()[0]
        conn.commit()
        cur.close()
        return {"id" : id_curso, "nome" : curso.nome, "carga_horaria" : curso.carga_horaria}
    finally:
        conn.close()

@router.put("/{id_curso}") # metodo para atualizar um curso existente
def atualizar_curso(curso: Curso, id_curso: int = Path(gt=0)):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("update curso set nome_curso = %s, carga_horaria = %s where id_curso = %s;", (curso.nome, curso.carga_horaria, id_curso))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="ID inexistente")
        conn.commit()
        cur.close()
        return {"id" : id_curso, "nome" : curso.nome, "carga_horaria" : curso.carga_horaria}
    finally:
        conn.close()

@router.patch("/{id_curso}") # metodo para atualizar parcialmente um curso
def atualizar_parcial_curso(curso: CursoPatch, id_curso: int = Path(gt=0)):
    COLUNAS = {"nome": "nome_curso", "carga_horaria": "carga_horaria"}
    dados = curso.model_dump(exclude_unset=True)

    if not dados:
        raise HTTPException(status_code=422, detail="Informe pelo menos um campo para atualizar.")
    if "nome" in dados and dados["nome"] is None:
        raise HTTPException(status_code=422, detail="O campo nome não pode ser nulo.")

    set_clause = ", ".join(f"{COLUNAS[campo]} = %s" for campo in dados)
    valores = list(dados.values()) + [id_curso]

    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(f"update curso set {set_clause} where id_curso = %s returning id_curso, nome_curso, carga_horaria;", valores)
        c = cur.fetchone()
        if c is None:
            raise HTTPException(status_code=404, detail="ID inexistente")
        conn.commit()
        cur.close()
        return {"id" : c[0], "nome" : c[1], "carga_horaria" : c[2]}
    finally:
        conn.close()

@router.delete("/{id_curso}") # metodo para deletar um curso existente
def deletar_curso(id_curso: int = Path(gt=0)):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("delete from curso where id_curso = %s;", (id_curso,))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="ID inexistente")
        conn.commit()
        cur.close()
        return {"mensagem" : f"Curso com ID {id_curso} deletado com sucesso"}
    except ForeignKeyViolation:
        conn.rollback()
        raise HTTPException(status_code=409, detail="Não é possível deletar o curso, pois existem alunos associados a ele.")
    finally:
        conn.close()