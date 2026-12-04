from datetime import date, datetime, time
from typing import Literal, Optional
from fastapi import APIRouter, HTTPException, Path
from pydantic import BaseModel, Field, field_validator, model_validator
from psycopg2.errors import ForeignKeyViolation
from database import get_connection

router = APIRouter(prefix="/solicitacoes-retirada", tags=["Solicitações de Retirada"])

CPF_REGEX = r"^\d{11}$"
StatusSolicitacao = Literal["PENDENTE", "EM_ANALISE", "APROVADA", "RECUSADA", "CANCELADA"]

def hora_atual() -> time:
    return datetime.now().time().replace(microsecond=0)

class SolicitacaoRetirada(BaseModel):
    cpf_usuario: str = Field(pattern=CPF_REGEX, examples=["10000039810"])
    id_objeto: int = Field(gt=0, examples=[1])
    data_solicitacao: date = Field(default_factory=date.today, examples=["2026-12-04"])
    hora_solicitacao: time = Field(default_factory=hora_atual, examples=["14:30:00"])
    status: StatusSolicitacao = Field(default="PENDENTE", examples=["PENDENTE"])
    descricao: Optional[str] = Field(default=None, max_length=255, examples=["Solicitação de retirada de fone de ouvido"])

    @model_validator(mode="after")
    def validar_data_hora_solicitacao(self) -> "SolicitacaoRetirada":
        if datetime.combine(self.data_solicitacao, self.hora_solicitacao) > datetime.now():
            raise ValueError("A data e hora da solicitação não podem ser maiores que o momento atual.")
        return self

class SolicitacaoRetiradaPatch(BaseModel):
    cpf_usuario: Optional[str] = Field(default=None, pattern=CPF_REGEX, examples=["10000039810"])
    id_objeto: Optional[int] = Field(default=None, gt=0, examples=[1])
    data_solicitacao: Optional[date] = Field(default=None, examples=["2026-12-04"])
    hora_solicitacao: Optional[time] = Field(default=None, examples=["14:30:00"])
    status: Optional[StatusSolicitacao] = Field(default=None, examples=["APROVADA"])
    descricao: Optional[str] = Field(default=None, max_length=255, examples=["Documentação conferida pela equipe"])

    @field_validator("data_solicitacao")
    @classmethod
    def validar_data_solicitacao(cls, valor: Optional[date]) -> Optional[date]:
        if valor is not None and valor > date.today():
            raise ValueError("A data da solicitação não pode ser maior que a data atual.")
        return valor

    @model_validator(mode="after")
    def validar_data_hora_solicitacao(self) -> "SolicitacaoRetiradaPatch":
        if self.data_solicitacao is not None and self.hora_solicitacao is not None:
            if datetime.combine(self.data_solicitacao, self.hora_solicitacao) > datetime.now():
                raise ValueError("A data e hora da solicitação não podem ser maiores que o momento atual.")
        elif self.hora_solicitacao is not None and self.data_solicitacao is None:
            if self.hora_solicitacao > datetime.now().time():
                raise ValueError("A hora da solicitação não pode ser maior que a hora atual.")
        return self

@router.get("")  # metodo para listar todas as solicitacoes de retirada
def listar_solicitacoes():
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            "select id_solicitacao, cpf_usuario, id_objeto, data_solicitacao, hora_solicitacao, status, descricao "
            "from solicitacao_retirada order by id_solicitacao;"
        )
        resultado = []
        solicitacoes = cur.fetchall()
        for s in solicitacoes:
            resultado.append({"id": s[0], "cpf_usuario": s[1], "id_objeto": s[2], "data_solicitacao": s[3], "hora_solicitacao": s[4], "status": s[5], "descricao": s[6],
            })
        cur.close()
        return {"solicitacoes": resultado}
    finally:
        conn.close()


@router.get("/{id_solicitacao}")  # metodo para buscar uma solicitacao de retirada pelo id
def buscar_solicitacao(id_solicitacao: int = Path(gt=0)):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            "select id_solicitacao, cpf_usuario, id_objeto, data_solicitacao, hora_solicitacao, status, descricao "
            "from solicitacao_retirada where id_solicitacao = %s;",
            (id_solicitacao,),
        )
        s = cur.fetchone()
        if s is None:
            raise HTTPException(status_code=404, detail="ID inexistente")
        cur.close()
        return {"id": s[0], "cpf_usuario": s[1], "id_objeto": s[2], "data_solicitacao": s[3], "hora_solicitacao": s[4], "status": s[5], "descricao": s[6],
        }
    finally:
        conn.close()


@router.post("", status_code=201)  # metodo para criar uma nova solicitacao de retirada
def criar_solicitacao(solicitacao: SolicitacaoRetirada):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            "insert into solicitacao_retirada (cpf_usuario, id_objeto, data_solicitacao, hora_solicitacao, status, descricao) "
            "values (%s, %s, %s, %s, %s, %s) returning id_solicitacao;",
            (
                solicitacao.cpf_usuario,
                solicitacao.id_objeto,
                solicitacao.data_solicitacao,
                solicitacao.hora_solicitacao,
                solicitacao.status,
                solicitacao.descricao,
            ),
        )
        id_solicitacao = cur.fetchone()[0]
        conn.commit()
        cur.close()
        return {
            "id": id_solicitacao,
            "cpf_usuario": solicitacao.cpf_usuario,
            "id_objeto": solicitacao.id_objeto,
            "data_solicitacao": solicitacao.data_solicitacao,
            "hora_solicitacao": solicitacao.hora_solicitacao,
            "status": solicitacao.status,
            "descricao": solicitacao.descricao,
        }
    except ForeignKeyViolation:
        conn.rollback()
        raise HTTPException(
            status_code=409,
            detail="Não é possível criar a solicitação, pois o CPF do usuário ou o ID do objeto informado não existe.",
        )
    finally:
        conn.close()


@router.put("/{id_solicitacao}")  # metodo para atualizar uma solicitacao de retirada existente
def atualizar_solicitacao(solicitacao: SolicitacaoRetirada, id_solicitacao: int = Path(gt=0)):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            "update solicitacao_retirada set cpf_usuario = %s, id_objeto = %s, data_solicitacao = %s, "
            "hora_solicitacao = %s, status = %s, descricao = %s where id_solicitacao = %s;",
            (
                solicitacao.cpf_usuario,
                solicitacao.id_objeto,
                solicitacao.data_solicitacao,
                solicitacao.hora_solicitacao,
                solicitacao.status,
                solicitacao.descricao,
                id_solicitacao,
            ),
        )
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="ID inexistente")
        conn.commit()
        cur.close()
        return {
            "id": id_solicitacao,
            "cpf_usuario": solicitacao.cpf_usuario,
            "id_objeto": solicitacao.id_objeto,
            "data_solicitacao": solicitacao.data_solicitacao,
            "hora_solicitacao": solicitacao.hora_solicitacao,
            "status": solicitacao.status,
            "descricao": solicitacao.descricao,
        }
    except ForeignKeyViolation:
        conn.rollback()
        raise HTTPException(
            status_code=409,
            detail="Não é possível atualizar a solicitação, pois o CPF do usuário ou o ID do objeto informado não existe.",
        )
    finally:
        conn.close()


@router.patch("/{id_solicitacao}")  # metodo para atualizar parcialmente uma solicitacao de retirada
def atualizar_parcial_solicitacao(solicitacao: SolicitacaoRetiradaPatch, id_solicitacao: int = Path(gt=0)):
    COLUNAS = {
        "cpf_usuario": "cpf_usuario",
        "id_objeto": "id_objeto",
        "data_solicitacao": "data_solicitacao",
        "hora_solicitacao": "hora_solicitacao",
        "status": "status",
        "descricao": "descricao",
    }
    NOTNULL_COLUMNS = {"cpf_usuario", "id_objeto", "data_solicitacao", "hora_solicitacao", "status"}

    dados = solicitacao.model_dump(exclude_unset=True)
    if not dados:
        raise HTTPException(status_code=422, detail="Informe pelo menos um campo para atualizar.")
    for campo in NOTNULL_COLUMNS:
        if campo in dados and dados[campo] is None:
            raise HTTPException(status_code=422, detail=f"O campo {campo} não pode ser nulo.")

    set_clause = ", ".join(f"{COLUNAS[campo]} = %s" for campo in dados)
    valores = list(dados.values()) + [id_solicitacao]

    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            f"update solicitacao_retirada set {set_clause} where id_solicitacao = %s "
            "returning id_solicitacao, cpf_usuario, id_objeto, data_solicitacao, hora_solicitacao, status, descricao;",
            valores,
        )
        s = cur.fetchone()
        if s is None:
            raise HTTPException(status_code=404, detail="ID inexistente")
        conn.commit()
        cur.close()
        return {
            "id": s[0],
            "cpf_usuario": s[1],
            "id_objeto": s[2],
            "data_solicitacao": s[3],
            "hora_solicitacao": s[4],
            "status": s[5],
            "descricao": s[6],
        }
    except ForeignKeyViolation:
        conn.rollback()
        raise HTTPException(
            status_code=409,
            detail="Não é possível atualizar a solicitação, pois o CPF do usuário ou o ID do objeto informado não existe.",
        )
    finally:
        conn.close()


@router.delete("/{id_solicitacao}")  # metodo para deletar uma solicitacao de retirada existente
def deletar_solicitacao(id_solicitacao: int = Path(gt=0)):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("delete from solicitacao_retirada where id_solicitacao = %s;", (id_solicitacao,))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="ID inexistente")
        conn.commit()
        cur.close()
        return {"mensagem": f"Solicitação de retirada com ID {id_solicitacao} deletada com sucesso"}
    except ForeignKeyViolation:
        conn.rollback()
        raise HTTPException(
            status_code=409,
            detail="Não é possível deletar a solicitação de retirada, pois existe uma devolução associada a ela.",
        )
    finally:
        conn.close()