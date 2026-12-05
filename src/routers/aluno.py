from typing import Optional
from fastapi import APIRouter, HTTPException, Path
from pydantic import BaseModel, Field
from psycopg2.errors import ForeignKeyViolation, UniqueViolation
from database import get_connection

router = APIRouter(prefix="/alunos", tags=["Alunos"])

CPF_REGEX = r"^\d{11}$"
MATRICULA_REGEX = r"^\d+$"


class AlunoBase(BaseModel):
    # Herda os atributos comuns para reutilização no PUT
    id_curso: int = Field(gt=0, examples=[7])
    matricula: str = Field(min_length=3, max_length=20, pattern=MATRICULA_REGEX, examples=["202100001"])


class Aluno(AlunoBase):
    # Herda id_curso e matricula, e adiciona o cpf obrigatório
    cpf: str = Field(pattern=CPF_REGEX, examples=["10000039810"])


class AlunoPatch(BaseModel):
    # Sobrescreve tornando os campos opcionais (default=None) para PATCH
    id_curso: Optional[int] = Field(default=None, gt=0, examples=[7])
    matricula: Optional[str] = Field(default=None, min_length=3, max_length=20, pattern=MATRICULA_REGEX, examples=["202100001"])


@router.get("")  # metodo para listar todos os alunos
def listar_alunos():
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("select cpf, id_curso, matricula from aluno order by cpf;")
        resultado = []
        alunos = cur.fetchall()
        for a in alunos:
            resultado.append({"cpf": a[0], "id_curso": a[1], "matricula": a[2]})
        cur.close()
        return {"alunos": resultado}
    finally:
        conn.close()


@router.get("/{cpf}")  # metodo para buscar um aluno pelo cpf
def buscar_aluno(cpf: str = Path(pattern=CPF_REGEX)):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("select cpf, id_curso, matricula from aluno where cpf = %s;", (cpf,))
        aluno = cur.fetchone()
        if aluno is None:
            raise HTTPException(status_code=404, detail="CPF inexistente")
        cur.close()
        return {"cpf": aluno[0], "id_curso": aluno[1], "matricula": aluno[2]}
    finally:
        conn.close()


@router.post("", status_code=201)  # metodo para criar um novo aluno
def criar_aluno(aluno: Aluno):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            "insert into aluno (cpf, id_curso, matricula) values (%s, %s, %s);",
            (aluno.cpf, aluno.id_curso, aluno.matricula),
        )
        conn.commit()
        cur.close()
        return {"cpf": aluno.cpf, "id_curso": aluno.id_curso, "matricula": aluno.matricula}
    except UniqueViolation:
        conn.rollback()
        raise HTTPException(
            status_code=409,
            detail="Não é possível criar o aluno, pois o CPF ou a matrícula informada já existe.",
        )
    except ForeignKeyViolation:
        conn.rollback()
        raise HTTPException(
            status_code=409,
            detail="Não é possível criar o aluno, pois o CPF do usuário ou o ID do curso informado não existe.",
        )
    finally:
        conn.close()


@router.put("/{cpf}")  # metodo para atualizar um aluno existente
def atualizar_aluno(aluno: AlunoBase, cpf: str = Path(pattern=CPF_REGEX)):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            "update aluno set id_curso = %s, matricula = %s where cpf = %s;",
            (aluno.id_curso, aluno.matricula, cpf),
        )
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="CPF inexistente")
        conn.commit()
        cur.close()
        return {"cpf": cpf, "id_curso": aluno.id_curso, "matricula": aluno.matricula}
    except UniqueViolation:
        conn.rollback()
        raise HTTPException(
            status_code=409,
            detail="Não é possível atualizar o aluno, pois a matrícula informada já existe.",
        )
    except ForeignKeyViolation:
        conn.rollback()
        raise HTTPException(
            status_code=409,
            detail="Não é possível atualizar o aluno, pois o ID do curso informado não existe.",
        )
    finally:
        conn.close()

@router.patch("/{cpf}")  # metodo para atualizar parcialmente um aluno
def atualizar_parcial_aluno(aluno: AlunoPatch, cpf: str = Path(pattern=CPF_REGEX)):
    COLUNAS = {"id_curso": "id_curso", "matricula": "matricula"}
    NOTNULL_COLUMNS = {"id_curso", "matricula"}
    dados = aluno.model_dump(exclude_unset=True)

    if not dados:
        raise HTTPException(status_code=422, detail="Informe pelo menos um campo para atualizar.")
    for campo in NOTNULL_COLUMNS:
        if campo in dados and dados[campo] is None:
            raise HTTPException(status_code=422, detail=f"O campo {campo} não pode ser nulo.")

    set_clause = ", ".join(f"{COLUNAS[campo]} = %s" for campo in dados)
    valores = list(dados.values()) + [cpf]

    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            f"update aluno set {set_clause} where cpf = %s returning cpf, id_curso, matricula;",
            valores,
        )
        a = cur.fetchone()
        if a is None:
            raise HTTPException(status_code=404, detail="CPF inexistente")
        conn.commit()
        cur.close()
        return {"cpf": a[0], "id_curso": a[1], "matricula": a[2]}
    except UniqueViolation:
        conn.rollback()
        raise HTTPException(
            status_code=409,
            detail="Não é possível atualizar o aluno, pois a matrícula informada já existe.",
        )
    except ForeignKeyViolation:
        conn.rollback()
        raise HTTPException(
            status_code=409,
            detail="Não é possível atualizar o aluno, pois o ID do curso informado não existe.",
        )
    finally:
        conn.close()


@router.delete("/{cpf}")  # metodo para deletar um aluno existente
def deletar_aluno(cpf: str = Path(pattern=CPF_REGEX)):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("delete from aluno where cpf = %s;", (cpf,))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="CPF inexistente")
        conn.commit()
        cur.close()
        return {"mensagem": "Aluno deletado com sucesso"}
    finally:
        conn.close()