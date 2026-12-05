from typing import Optional
from fastapi import APIRouter, HTTPException, Path
from pydantic import BaseModel, Field
from psycopg2.errors import ForeignKeyViolation, UniqueViolation
from database import get_connection

router = APIRouter(prefix="/gerentes", tags=["Gerentes de Achados e Perdidos"])

CPF_REGEX = r"^\d{11}$"


class Gerente(BaseModel):  # modelo de dados para criar/atualizar um gerente
    cpf: str = Field(pattern=CPF_REGEX, examples=["10095046305"])


class GerentePatch(BaseModel):  # modelo para atualização parcial de um gerente
    cpf: Optional[str] = Field(default=None, pattern=CPF_REGEX, examples=["10095046305"])

@router.get("")  # metodo para listar todos os gerentes
def listar_gerentes():
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("select cpf from gerente_achados_e_perdidos order by cpf;")
        resultado = []
        gerentes = cur.fetchall()
        for g in gerentes:
            resultado.append({"cpf": g[0]})
        cur.close()
        return {"gerentes": resultado}
    finally:
        conn.close()

@router.get("/{cpf}")  # metodo para buscar um gerente pelo cpf
def buscar_gerente(cpf: str = Path(pattern=CPF_REGEX)):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("select cpf from gerente_achados_e_perdidos where cpf = %s;", (cpf,))
        gerente = cur.fetchone()
        if gerente is None:
            raise HTTPException(status_code=404, detail="CPF inexistente")
        cur.close()
        return {"cpf": gerente[0]}
    finally:
        conn.close()

@router.post("", status_code=201)  # metodo para criar um novo gerente
def criar_gerente(gerente: Gerente):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("insert into gerente_achados_e_perdidos (cpf) values (%s);", (gerente.cpf,))
        conn.commit()
        cur.close()
        return {"cpf": gerente.cpf}
    except UniqueViolation:
        conn.rollback()
        raise HTTPException(
            status_code=409,
            detail="Não é possível criar o gerente, pois o CPF informado já está cadastrado como gerente.",
        )
    except ForeignKeyViolation:
        conn.rollback()
        raise HTTPException(
            status_code=409,
            detail="Não é possível criar o gerente, pois o CPF informado não pertence a um funcionário cadastrado.",
        )
    finally:
        conn.close()


@router.put("/{cpf}")  # metodo para atualizar um gerente existente
def atualizar_gerente(gerente: Gerente, cpf: str = Path(pattern=CPF_REGEX)):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            "update gerente_achados_e_perdidos set cpf = %s where cpf = %s;",
            (gerente.cpf, cpf),
        )
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="CPF inexistente")
        conn.commit()
        cur.close()
        return {"cpf": gerente.cpf}
    except UniqueViolation:
        conn.rollback()
        raise HTTPException(
            status_code=409,
            detail="Não é possível atualizar o gerente, pois o novo CPF informado já está cadastrado como gerente.",
        )
    except ForeignKeyViolation:
        conn.rollback()
        raise HTTPException(
            status_code=409,
            detail="Não é possível atualizar o gerente, pois o novo CPF não é um funcionário ou o gerente atual possui devoluções vinculadas.",
        )
    finally:
        conn.close()

@router.patch("/{cpf}")  # metodo para atualizar parcialmente um gerente
def atualizar_parcial_gerente(gerente: GerentePatch, cpf: str = Path(pattern=CPF_REGEX)):
    COLUNAS = {"cpf": "cpf"}
    NOTNULL_COLUMNS = {"cpf"}
    dados = gerente.model_dump(exclude_unset=True)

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
            f"update gerente_achados_e_perdidos set {set_clause} where cpf = %s returning cpf;",
            valores,
        )
        g = cur.fetchone()
        if g is None:
            raise HTTPException(status_code=404, detail="CPF inexistente")
        conn.commit()
        cur.close()
        return {"cpf": g[0]}
    except UniqueViolation:
        conn.rollback()
        raise HTTPException(
            status_code=409,
            detail="Não é possível atualizar o gerente, pois o novo CPF informado já está cadastrado como gerente.",
        )
    except ForeignKeyViolation:
        conn.rollback()
        raise HTTPException(
            status_code=409,
            detail="Não é possível atualizar o gerente, pois o novo CPF não é um funcionário ou o gerente atual possui devoluções vinculadas.",
        )
    finally:
        conn.close()


@router.delete("/{cpf}")  # metodo para deletar um gerente existente
def deletar_gerente(cpf: str = Path(pattern=CPF_REGEX)):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("delete from gerente_achados_e_perdidos where cpf = %s;", (cpf,))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="CPF inexistente")
        conn.commit()
        cur.close()
        return {"mensagem": "Gerente deletado com sucesso"}
    except ForeignKeyViolation:
        conn.rollback()
        raise HTTPException(
            status_code=409,
            detail="Não é possível deletar o gerente, pois existem devoluções associadas a ele.",
        )
    finally:
        conn.close()