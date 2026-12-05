from datetime import date
from typing import Literal, Optional
from fastapi import APIRouter, HTTPException, Path
from pydantic import BaseModel, Field, field_validator
from psycopg2.errors import ForeignKeyViolation, UniqueViolation
from database import get_connection

router = APIRouter(prefix="/devolucoes", tags=["Devoluções"])

CPF_REGEX = r"^\d{11}$"
StatusDevolucao = Literal["PENDENTE", "CONCLUIDA", "CANCELADA"]


class Devolucao(BaseModel):  # modelo de dados para criar/atualizar uma devolução
    cpf_usuario: str = Field(pattern=CPF_REGEX, examples=["10062614860"])
    id_objeto: int = Field(gt=0, examples=[1])
    cpf_gerente: str = Field(pattern=CPF_REGEX, examples=["10097472743"])
    id_solicitacao: int = Field(gt=0, examples=[1])
    descricao: Optional[str] = Field(
        default=None,
        max_length=255,
        examples=["Devolução de fone de ouvido ao solicitante"],
    )
    data_devolucao: date = Field(default_factory=date.today, examples=["2026-12-05"])
    status: StatusDevolucao = Field(default="PENDENTE", examples=["PENDENTE"])

    @field_validator("data_devolucao")
    @classmethod
    def validar_data_devolucao(cls, valor: date) -> date:
        if valor > date.today():
            raise ValueError("A data da devolução não pode ser maior que a data atual.")
        return valor

class DevolucaoPatch(BaseModel):  # modelo para atualização parcial de uma devolução
    cpf_usuario: Optional[str] = Field(default=None, pattern=CPF_REGEX, examples=["10062614860"])
    id_objeto: Optional[int] = Field(default=None, gt=0, examples=[1])
    cpf_gerente: Optional[str] = Field(default=None, pattern=CPF_REGEX, examples=["10097472743"])
    id_solicitacao: Optional[int] = Field(default=None, gt=0, examples=[1])
    descricao: Optional[str] = Field(
        default=None,
        max_length=255,
        examples=["Devolução concluída mediante apresentação de documento"],
    )
    data_devolucao: Optional[date] = Field(default=None, examples=["2026-12-05"])
    status: Optional[StatusDevolucao] = Field(default=None, examples=["CONCLUIDA"])

    @field_validator("data_devolucao")
    @classmethod
    def validar_data_devolucao(cls, valor: Optional[date]) -> Optional[date]:
        if valor is not None and valor > date.today():
            raise ValueError("A data da devolução não pode ser maior que a data atual.")
        return valor


@router.get("")  # metodo para listar todas as devolucoes
def listar_devolucoes():
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            "select id_devolucao, cpf_usuario, id_objeto, cpf_gerente, id_solicitacao, "
            "descricao_devolucao, data_devolucao, status from devolucao order by id_devolucao;"
        )
        resultado = []
        devolucoes = cur.fetchall()
        for d in devolucoes:
            resultado.append({
                "id": d[0],
                "cpf_usuario": d[1],
                "id_objeto": d[2],
                "cpf_gerente": d[3],
                "id_solicitacao": d[4],
                "descricao": d[5],
                "data_devolucao": d[6],
                "status": d[7],
            })
        cur.close()
        return {"devolucoes": resultado}
    finally:
        conn.close()


@router.get("/{id_devolucao}")  # metodo para buscar uma devolucao pelo id
def buscar_devolucao(id_devolucao: int = Path(gt=0)):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            "select id_devolucao, cpf_usuario, id_objeto, cpf_gerente, id_solicitacao, "
            "descricao_devolucao, data_devolucao, status from devolucao where id_devolucao = %s;",
            (id_devolucao,),
        )
        d = cur.fetchone()
        if d is None:
            raise HTTPException(status_code=404, detail="ID inexistente")
        cur.close()
        return {
            "id": d[0],
            "cpf_usuario": d[1],
            "id_objeto": d[2],
            "cpf_gerente": d[3],
            "id_solicitacao": d[4],
            "descricao": d[5],
            "data_devolucao": d[6],
            "status": d[7],
        }
    finally:
        conn.close()


@router.post("", status_code=201)  # metodo para criar uma nova devolucao
def criar_devolucao(devolucao: Devolucao):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            "insert into devolucao (cpf_usuario, id_objeto, cpf_gerente, id_solicitacao, "
            "descricao_devolucao, data_devolucao, status) values (%s, %s, %s, %s, %s, %s, %s) "
            "returning id_devolucao;",
            (
                devolucao.cpf_usuario,
                devolucao.id_objeto,
                devolucao.cpf_gerente,
                devolucao.id_solicitacao,
                devolucao.descricao,
                devolucao.data_devolucao,
                devolucao.status,
            ),
        )
        id_devolucao = cur.fetchone()[0]
        conn.commit()
        cur.close()
        return {
            "id": id_devolucao,
            "cpf_usuario": devolucao.cpf_usuario,
            "id_objeto": devolucao.id_objeto,
            "cpf_gerente": devolucao.cpf_gerente,
            "id_solicitacao": devolucao.id_solicitacao,
            "descricao": devolucao.descricao,
            "data_devolucao": devolucao.data_devolucao,
            "status": devolucao.status,
        }
    except UniqueViolation:
        conn.rollback()
        raise HTTPException(
            status_code=409,
            detail="Não é possível criar a devolução, pois o objeto ou a solicitação informada já possui uma devolução registrada.",
        )
    except ForeignKeyViolation:
        conn.rollback()
        raise HTTPException(
            status_code=409,
            detail="Não é possível criar a devolução, pois o CPF do usuário, CPF do gerente, ID do objeto ou ID da solicitação não existe.",
        )
    finally:
        conn.close()


@router.put("/{id_devolucao}")  # metodo para atualizar uma devolucao existente
def atualizar_devolucao(devolucao: Devolucao, id_devolucao: int = Path(gt=0)):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            "update devolucao set cpf_usuario = %s, id_objeto = %s, cpf_gerente = %s, "
            "id_solicitacao = %s, descricao_devolucao = %s, data_devolucao = %s, status = %s "
            "where id_devolucao = %s;",
            (
                devolucao.cpf_usuario,
                devolucao.id_objeto,
                devolucao.cpf_gerente,
                devolucao.id_solicitacao,
                devolucao.descricao,
                devolucao.data_devolucao,
                devolucao.status,
                id_devolucao,
            ),
        )
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="ID inexistente")
        conn.commit()
        cur.close()
        return {
            "id": id_devolucao,
            "cpf_usuario": devolucao.cpf_usuario,
            "id_objeto": devolucao.id_objeto,
            "cpf_gerente": devolucao.cpf_gerente,
            "id_solicitacao": devolucao.id_solicitacao,
            "descricao": devolucao.descricao,
            "data_devolucao": devolucao.data_devolucao,
            "status": devolucao.status,
        }
    except UniqueViolation:
        conn.rollback()
        raise HTTPException(
            status_code=409,
            detail="Não é possível atualizar a devolução, pois o objeto ou a solicitação informada já possui outra devolução registrada.",
        )
    except ForeignKeyViolation:
        conn.rollback()
        raise HTTPException(
            status_code=409,
            detail="Não é possível atualizar a devolução, pois o CPF do usuário, CPF do gerente, ID do objeto ou ID da solicitação não existe.",
        )
    finally:
        conn.close()


@router.patch("/{id_devolucao}")  # metodo para atualizar parcialmente uma devolucao
def atualizar_parcial_devolucao(devolucao: DevolucaoPatch, id_devolucao: int = Path(gt=0)):
    COLUNAS = {
        "cpf_usuario": "cpf_usuario",
        "id_objeto": "id_objeto",
        "cpf_gerente": "cpf_gerente",
        "id_solicitacao": "id_solicitacao",
        "descricao": "descricao_devolucao",
        "data_devolucao": "data_devolucao",
        "status": "status",
    }
    NOTNULL_COLUMNS = {
        "cpf_usuario",
        "id_objeto",
        "cpf_gerente",
        "id_solicitacao",
        "data_devolucao",
        "status",
    }

    dados = devolucao.model_dump(exclude_unset=True)
    if not dados:
        raise HTTPException(status_code=422, detail="Informe pelo menos um campo para atualizar.")
    for campo in NOTNULL_COLUMNS:
        if campo in dados and dados[campo] is None:
            raise HTTPException(status_code=422, detail=f"O campo {campo} não pode ser nulo.")

    set_clause = ", ".join(f"{COLUNAS[campo]} = %s" for campo in dados)
    valores = list(dados.values()) + [id_devolucao]

    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            f"update devolucao set {set_clause} where id_devolucao = %s "
            "returning id_devolucao, cpf_usuario, id_objeto, cpf_gerente, id_solicitacao, "
            "descricao_devolucao, data_devolucao, status;",
            valores,
        )
        d = cur.fetchone()
        if d is None:
            raise HTTPException(status_code=404, detail="ID inexistente")
        conn.commit()
        cur.close()
        return {
            "id": d[0],
            "cpf_usuario": d[1],
            "id_objeto": d[2],
            "cpf_gerente": d[3],
            "id_solicitacao": d[4],
            "descricao": d[5],
            "data_devolucao": d[6],
            "status": d[7],
        }
    except UniqueViolation:
        conn.rollback()
        raise HTTPException(
            status_code=409,
            detail="Não é possível atualizar a devolução, pois o objeto ou a solicitação informada já possui outra devolução registrada.",
        )
    except ForeignKeyViolation:
        conn.rollback()
        raise HTTPException(
            status_code=409,
            detail="Não é possível atualizar a devolução, pois o CPF do usuário, CPF do gerente, ID do objeto ou ID da solicitação não existe.",
        )
    finally:
        conn.close()


@router.delete("/{id_devolucao}")  # metodo para deletar uma devolucao existente
def deletar_devolucao(id_devolucao: int = Path(gt=0)):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("delete from devolucao where id_devolucao = %s;", (id_devolucao,))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="ID inexistente")
        conn.commit()
        cur.close()
        return {"mensagem": f"Devolução com ID {id_devolucao} deletada com sucesso"}
    finally:
        conn.close()