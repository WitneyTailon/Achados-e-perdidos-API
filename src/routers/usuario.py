from typing import Optional
from fastapi import APIRouter, HTTPException, Path
from pydantic import BaseModel, Field
from psycopg2.errors import ForeignKeyViolation, UniqueViolation
from database import get_connection

router = APIRouter(prefix="/usuarios", tags=["Usuarios"])

CPF_REGEX = r"^\d{11}$"

class UsuarioBase(BaseModel):
    nome: str = Field(min_length=3, max_length=100)
    email: str = Field(pattern=r"^[\w\.-]+@[\w\.-]+\.\w+$")
    telefone: Optional[str] = None

class Usuario(UsuarioBase):
    # Herda nome, email e telefone, e adiciona o cpf obrigatório
    cpf: str = Field(pattern=CPF_REGEX)

class UsuarioPatch(BaseModel):
    # Sobrescreve tornando os campos opcionais (default=None) para PATCH
    nome: Optional[str] = Field(default=None, min_length=3, max_length=100)
    email: Optional[str] = Field(default=None, pattern=r"^[\w\.-]+@[\w\.-]+\.\w+$")
    telefone: Optional[str] = None

@router.get("") #metodo para listar todos os usuarios
def listar_usuarios():
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("select cpf, nome, telefone, email from usuario order by cpf;")
        resultado = []
        usuarios = cur.fetchall()
        for u in usuarios:
            resultado.append({"cpf" : u[0], "nome" : u[1], "telefone" : u[2], "email" : u[3]})
        return {"usuarios" : resultado}
    finally:
        conn.close()

@router.get("/{cpf}") # metodo para buscar um usuario pelo cpf
def buscar_usuario(cpf: str = Path(pattern=CPF_REGEX)):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("select cpf, nome, telefone, email from usuario where cpf = %s;", (cpf,))
        usuario = cur.fetchone()
        if usuario is None:
            raise HTTPException(status_code=404, detail="CPF inexistente")
        return {"cpf" : usuario[0], "nome" : usuario[1], "telefone" : usuario[2], "email" : usuario[3]}
    finally:
        conn.close()

@router.post("", status_code=201) # metodo para criar um novo usuario
def criar_usuario(usuario: Usuario):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("insert into usuario (cpf, nome, telefone, email) values (%s, %s, %s, %s);", (usuario.cpf, usuario.nome, usuario.telefone, usuario.email))
        conn.commit()
        return {"cpf" : usuario.cpf, "nome" : usuario.nome, "telefone" : usuario.telefone, "email" : usuario.email}
    except UniqueViolation:
        conn.rollback()
        raise HTTPException(status_code=409, detail="Não é possível criar o usuário, pois o CPF ou o email informado já existe.")
    finally:
        conn.close()

@router.put("/{cpf}") # metodo para atualizar um usuario existente
def atualizar_usuario(usuario: UsuarioBase , cpf: str = Path(pattern=CPF_REGEX)):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("update usuario set nome = %s, telefone = %s, email = %s where cpf = %s;", (usuario.nome, usuario.telefone, usuario.email, cpf))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="CPF inexistente")
        conn.commit()
        return {"cpf" : cpf, "nome" : usuario.nome, "telefone" : usuario.telefone, "email" : usuario.email}
    except UniqueViolation:
        conn.rollback()
        raise HTTPException(status_code=409, detail="Não é possível atualizar o usuário, pois o email informado já existe.")
    finally:
        conn.close()

@router.patch("/{cpf}") # metodo para atualizar parcialmente um usuario
def atualizar_parcial_usuario(usuario: UsuarioPatch, cpf: str = Path(pattern=CPF_REGEX)):
    COLUNAS = {"nome" : "nome", "telefone" : "telefone", "email" : "email"}
    NOTNULL_COLUMNS = {"nome": "nome", "email": "email"}
    dados = usuario.model_dump(exclude_unset=True)
    if not dados:
        raise HTTPException(status_code=422, detail="Informe pelo menos um campo para atualizar.")
    for campo in NOTNULL_COLUMNS:
        if campo in dados and dados[campo] is None:
            raise HTTPException(status_code=422, detail=f"O campo {campo} não pode ser nulo.")
    set_clause = ", ".join(f"{campo} = %s" for campo in dados)
    valores = list(dados.values()) + [cpf]
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            f"update usuario set {set_clause} where cpf = %s returning cpf, nome, telefone, email;",
            valores,
        )
        u = cur.fetchone()
        if u is None:
            raise HTTPException(status_code=404, detail="CPF inexistente")
        conn.commit()
        return {"cpf": u[0], "nome": u[1], "telefone": u[2], "email": u[3]}
    except UniqueViolation:
        conn.rollback()
        raise HTTPException(status_code=409, detail="Não é possível atualizar o usuário, pois o email informado já existe.")
    finally:
        conn.close()

@router.delete("/{cpf}") # metodo para deletar um usuario existente
def deletar_usuario(cpf: str = Path(pattern=CPF_REGEX)):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("delete from usuario where cpf = %s;", (cpf,))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="CPF inexistente")
        conn.commit()
        return {"mensagem" : "Usuário deletado com sucesso"}
    except ForeignKeyViolation:
        conn.rollback()
        raise HTTPException(status_code=409, detail="Não é possível deletar o usuário, pois existem tabelas relacionadas a ele.")
    finally:
        conn.close()