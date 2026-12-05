from typing import Literal, Optional
from fastapi import APIRouter, HTTPException, Path
from pydantic import BaseModel, Field
from psycopg2.errors import ForeignKeyViolation
from database import get_connection

router = APIRouter(prefix="/comprovantes-propriedade", tags=["Comprovantes de Propriedade"])

TipoComprovante = Literal["DOCUMENTO", "FOTO", "DESCRICAO", "OUTRO"]
ResultadoComprovante = Literal["PENDENTE", "APROVADO", "REPROVADO"]

class ComprovantePropriedade(BaseModel):  # modelo de dados para criar/atualizar um comprovante de propriedade
    id_solicitacao: int = Field(gt=0, examples=[1])
    tipo: TipoComprovante = Field(examples=["DESCRICAO"])
    descricao: Optional[str] = Field(
        default=None,
        max_length=255,
        examples=["Descrição detalhada de características internas do objeto"],
    )
    resultado: ResultadoComprovante = Field(default="PENDENTE", examples=["PENDENTE"])

class ComprovantePropriedadePatch(BaseModel):  # modelo para atualização parcial de um comprovante de propriedade
    id_solicitacao: Optional[int] = Field(default=None, gt=0, examples=[1])
    tipo: Optional[TipoComprovante] = Field(default=None, examples=["DOCUMENTO"])
    descricao: Optional[str] = Field(
        default=None,
        max_length=255,
        examples=["Documento pessoal com foto apresentado pelo solicitante"],
    )
    resultado: Optional[ResultadoComprovante] = Field(default=None, examples=["APROVADO"])


@router.get("")  # metodo para listar todos os comprovantes de propriedade
def listar_comprovantes():
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            "select id_comprovante, id_solicitacao, tipo, descricao_comprovante_propriedade, resultado "
            "from comprovante_propriedade order by id_comprovante;"
        )
        resultado = []
        comprovantes = cur.fetchall()
        for c in comprovantes:
            resultado.append({
                "id": c[0],
                "id_solicitacao": c[1],
                "tipo": c[2],
                "descricao": c[3],
                "resultado": c[4],
            })
        cur.close()
        return {"comprovantes": resultado}
    finally:
        conn.close()

@router.get("/{id_comprovante}")  # metodo para buscar um comprovante de propriedade pelo id
def buscar_comprovante(id_comprovante: int = Path(gt=0)):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            "select id_comprovante, id_solicitacao, tipo, descricao_comprovante_propriedade, resultado "
            "from comprovante_propriedade where id_comprovante = %s;",
            (id_comprovante,),
        )
        c = cur.fetchone()
        if c is None:
            raise HTTPException(status_code=404, detail="ID inexistente")
        cur.close()
        return {
            "id": c[0],
            "id_solicitacao": c[1],
            "tipo": c[2],
            "descricao": c[3],
            "resultado": c[4],
        }
    finally:
        conn.close()


@router.post("", status_code=201)  # metodo para criar um novo comprovante de propriedade
def criar_comprovante(comprovante: ComprovantePropriedade):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            "insert into comprovante_propriedade (id_solicitacao, tipo, descricao_comprovante_propriedade, resultado) "
            "values (%s, %s, %s, %s) returning id_comprovante;",
            (
                comprovante.id_solicitacao,
                comprovante.tipo,
                comprovante.descricao,
                comprovante.resultado,
            ),
        )
        id_comprovante = cur.fetchone()[0]
        conn.commit()
        cur.close()
        return {
            "id": id_comprovante,
            "id_solicitacao": comprovante.id_solicitacao,
            "tipo": comprovante.tipo,
            "descricao": comprovante.descricao,
            "resultado": comprovante.resultado,
        }
    except ForeignKeyViolation:
        conn.rollback()
        raise HTTPException(
            status_code=409,
            detail="Não é possível criar o comprovante, pois o ID da solicitação de retirada informado não existe.",
        )
    finally:
        conn.close()


@router.put("/{id_comprovante}")  # metodo para atualizar um comprovante de propriedade existente
def atualizar_comprovante(comprovante: ComprovantePropriedade, id_comprovante: int = Path(gt=0)):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            "update comprovante_propriedade set id_solicitacao = %s, tipo = %s, "
            "descricao_comprovante_propriedade = %s, resultado = %s where id_comprovante = %s;",
            (
                comprovante.id_solicitacao,
                comprovante.tipo,
                comprovante.descricao,
                comprovante.resultado,
                id_comprovante,
            ),
        )
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="ID inexistente")
        conn.commit()
        cur.close()
        return {
            "id": id_comprovante,
            "id_solicitacao": comprovante.id_solicitacao,
            "tipo": comprovante.tipo,
            "descricao": comprovante.descricao,
            "resultado": comprovante.resultado,
        }
    except ForeignKeyViolation:
        conn.rollback()
        raise HTTPException(
            status_code=409,
            detail="Não é possível atualizar o comprovante, pois o ID da solicitação de retirada informado não existe.",
        )
    finally:
        conn.close()

@router.patch("/{id_comprovante}")  # metodo para atualizar parcialmente um comprovante de propriedade
def atualizar_parcial_comprovante(comprovante: ComprovantePropriedadePatch, id_comprovante: int = Path(gt=0)):
    COLUNAS = {
        "id_solicitacao": "id_solicitacao",
        "tipo": "tipo",
        "descricao": "descricao_comprovante_propriedade",
        "resultado": "resultado",
    }
    NOTNULL_COLUMNS = {"id_solicitacao", "tipo", "resultado"}

    dados = comprovante.model_dump(exclude_unset=True)
    if not dados:
        raise HTTPException(status_code=422, detail="Informe pelo menos um campo para atualizar.")
    for campo in NOTNULL_COLUMNS:
        if campo in dados and dados[campo] is None:
            raise HTTPException(status_code=422, detail=f"O campo {campo} não pode ser nulo.")

    set_clause = ", ".join(f"{COLUNAS[campo]} = %s" for campo in dados)
    valores = list(dados.values()) + [id_comprovante]

    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            f"update comprovante_propriedade set {set_clause} where id_comprovante = %s "
            "returning id_comprovante, id_solicitacao, tipo, descricao_comprovante_propriedade, resultado;",
            valores,
        )
        c = cur.fetchone()
        if c is None:
            raise HTTPException(status_code=404, detail="ID inexistente")
        conn.commit()
        cur.close()
        return {
            "id": c[0],
            "id_solicitacao": c[1],
            "tipo": c[2],
            "descricao": c[3],
            "resultado": c[4],
        }
    except ForeignKeyViolation:
        conn.rollback()
        raise HTTPException(
            status_code=409,
            detail="Não é possível atualizar o comprovante, pois o ID da solicitação de retirada informado não existe.",
        )
    finally:
        conn.close()

@router.delete("/{id_comprovante}")  # metodo para deletar um comprovante de propriedade existente
def deletar_comprovante(id_comprovante: int = Path(gt=0)):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("delete from comprovante_propriedade where id_comprovante = %s;", (id_comprovante,))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="ID inexistente")
        conn.commit()
        cur.close()
        return {"mensagem": f"Comprovante de propriedade com ID {id_comprovante} deletado com sucesso"}
    finally:
        conn.close()