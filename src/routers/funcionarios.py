from typing import Optional
from fastapi import APIRouter, HTTPException, Path
from pydantic import BaseModel, Field
from psycopg2.errors import ForeignKeyViolation, UniqueViolation
from database import get_connection

router = APIRouter(prefix="/funcionarios", tags=["Funcionários"])

CPF_REGEX = r"^\d{11}$"
MATRICULA_REGEX = r"^\d+$"

class FuncionarioBase(BaseModel):
    # Herda os atributos comuns para reutilização no PUT
    id_cargo: int = Field(gt=0, examples=[15])
    matricula_funcional: str = Field(
        min_length=3,
        max_length=20,
        pattern=MATRICULA_REGEX,
        examples=["1800009"],
    )

class Funcionario(FuncionarioBase):
    # Herda id_cargo e matricula_funcional, e adiciona o cpf obrigatório
    cpf: str = Field(pattern=CPF_REGEX, examples=["10095046305"])

class FuncionarioPatch(BaseModel):
    # Sobrescreve tornando os campos opcionais (default=None) para PATCH
    id_cargo: Optional[int] = Field(default=None, gt=0, examples=[15])
    matricula_funcional: Optional[str] = Field(
        default=None,
        min_length=3,
        max_length=20,
        pattern=MATRICULA_REGEX,
        examples=["1800009"],
    )

@router.get("")  # metodo para listar todos os funcionarios
def listar_funcionarios():
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("select cpf, id_cargo, matricula_funcional from funcionario order by cpf;")
        resultado = []
        funcionarios = cur.fetchall()
        for f in funcionarios:
            resultado.append({"cpf": f[0], "id_cargo": f[1], "matricula_funcional": f[2]})
        cur.close()
        return {"funcionarios": resultado}
    finally:
        conn.close()

@router.get("/{cpf}")  # metodo para buscar um funcionario pelo cpf
def buscar_funcionario(cpf: str = Path(pattern=CPF_REGEX)):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("select cpf, id_cargo, matricula_funcional from funcionario where cpf = %s;", (cpf,))
        funcionario = cur.fetchone()
        if funcionario is None:
            raise HTTPException(status_code=404, detail="CPF inexistente")
        cur.close()
        return {"cpf": funcionario[0], "id_cargo": funcionario[1], "matricula_funcional": funcionario[2]}
    finally:
        conn.close()


@router.post("", status_code=201)  # metodo para criar um novo funcionario
def criar_funcionario(funcionario: Funcionario):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            "insert into funcionario (cpf, id_cargo, matricula_funcional) values (%s, %s, %s);",
            (funcionario.cpf, funcionario.id_cargo, funcionario.matricula_funcional),
        )
        conn.commit()
        cur.close()
        return {
            "cpf": funcionario.cpf,
            "id_cargo": funcionario.id_cargo,
            "matricula_funcional": funcionario.matricula_funcional,
        }
    except UniqueViolation:
        conn.rollback()
        raise HTTPException(
            status_code=409,
            detail="Não é possível criar o funcionário, pois o CPF ou a matrícula funcional informada já existe.",
        )
    except ForeignKeyViolation:
        conn.rollback()
        raise HTTPException(
            status_code=409,
            detail="Não é possível criar o funcionário, pois o CPF do usuário ou o ID do cargo informado não existe.",
        )
    finally:
        conn.close()


@router.put("/{cpf}")  # metodo para atualizar um funcionario existente
def atualizar_funcionario(funcionario: FuncionarioBase, cpf: str = Path(pattern=CPF_REGEX)):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            "update funcionario set id_cargo = %s, matricula_funcional = %s where cpf = %s;",
            (funcionario.id_cargo, funcionario.matricula_funcional, cpf),
        )
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="CPF inexistente")
        conn.commit()
        cur.close()
        return {
            "cpf": cpf,
            "id_cargo": funcionario.id_cargo,
            "matricula_funcional": funcionario.matricula_funcional,
        }
    except UniqueViolation:
        conn.rollback()
        raise HTTPException(
            status_code=409,
            detail="Não é possível atualizar o funcionário, pois a matrícula funcional informada já existe.",
        )
    except ForeignKeyViolation:
        conn.rollback()
        raise HTTPException(
            status_code=409,
            detail="Não é possível atualizar o funcionário, pois o ID do cargo informado não existe.",
        )
    finally:
        conn.close()


@router.patch("/{cpf}")  # metodo para atualizar parcialmente um funcionario
def atualizar_parcial_funcionario(funcionario: FuncionarioPatch, cpf: str = Path(pattern=CPF_REGEX)):
    COLUNAS = {"id_cargo": "id_cargo", "matricula_funcional": "matricula_funcional"}
    NOTNULL_COLUMNS = {"id_cargo", "matricula_funcional"}
    dados = funcionario.model_dump(exclude_unset=True)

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
            f"update funcionario set {set_clause} where cpf = %s returning cpf, id_cargo, matricula_funcional;",
            valores,
        )
        f = cur.fetchone()
        if f is None:
            raise HTTPException(status_code=404, detail="CPF inexistente")
        conn.commit()
        cur.close()
        return {"cpf": f[0], "id_cargo": f[1], "matricula_funcional": f[2]}
    except UniqueViolation:
        conn.rollback()
        raise HTTPException(
            status_code=409,
            detail="Não é possível atualizar o funcionário, pois a matrícula funcional informada já existe.",
        )
    except ForeignKeyViolation:
        conn.rollback()
        raise HTTPException(
            status_code=409,
            detail="Não é possível atualizar o funcionário, pois o ID do cargo informado não existe.",
        )
    finally:
        conn.close()


@router.delete("/{cpf}")  # metodo para deletar um funcionario existente
def deletar_funcionario(cpf: str = Path(pattern=CPF_REGEX)):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("delete from funcionario where cpf = %s;", (cpf,))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="CPF inexistente")
        conn.commit()
        cur.close()
        return {"mensagem": "Funcionário deletado com sucesso"}
    except ForeignKeyViolation:
        conn.rollback()
        raise HTTPException(
            status_code=409,
            detail="Não é possível deletar o funcionário, pois existem registros de devolução vinculados a ele.",
        )
    finally:
        conn.close()