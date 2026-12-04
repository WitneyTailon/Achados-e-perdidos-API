from typing import Optional
from fastapi import APIRouter, HTTPException, Path
from pydantic import BaseModel, Field, field_validator, model_validator
from psycopg2.errors import ForeignKeyViolation
from database import get_connection
from datetime import date, datetime, time
from typing import Literal

router = APIRouter(prefix="/avisos", tags=["Avisos"])

def hora_atual() -> time:
    return datetime.now().time().replace(microsecond=0)

class Aviso(BaseModel):  # modelo de dados para criar/atualizar um aviso
    cpf_usuario: str = Field(pattern=r"^\d{11}$")
    id_objeto: int = Field(..., gt=0)
    data_envio: date = Field(default_factory=date.today)
    hora_envio: time = Field(default_factory=hora_atual)
    descricao: Optional[str] = Field(None, max_length=255)
    status: Literal["ATIVO", "ENCERRADO"] = "ATIVO"
    tipo: Literal["ACHADO", "PERDIDO"]

    @model_validator(mode="after")
    def validar_data_hora_envio(self) -> "Aviso":
        agora = datetime.now()
        envio = datetime.combine(self.data_envio, self.hora_envio)
        if envio > agora:
            raise ValueError("A data e hora de envio não podem ser maiores que o momento atual.")
        return self

    @field_validator("data_envio")
    @classmethod
    def validar_data_envio(cls, valor: date) -> date:
        if valor > date.today():
            raise ValueError("A data de envio não pode ser maior que a data atual.")
        return valor

class AvisoPatch(BaseModel):  # modelo para atualização parcial de um aviso
    cpf_usuario: Optional[str] = Field(None, pattern=r"^\d{11}$")
    id_objeto: Optional[int] = Field(None, gt=0)
    data_envio: Optional[date] = Field(None)
    hora_envio: Optional[time] = Field(None)
    descricao: Optional[str] = Field(None, max_length=255)
    status: Optional[Literal["ATIVO", "ENCERRADO"]] = None
    tipo: Optional[Literal["ACHADO", "PERDIDO"]] = None

    @field_validator("data_envio")
    @classmethod
    def validar_data_envio(cls, valor: Optional[date]) -> Optional[date]:
        if valor is not None and valor > date.today():
            raise ValueError("A data de envio não pode ser maior que a data atual.")
        return valor

    @model_validator(mode="after")
    def validar_data_hora_envio(self) -> "AvisoPatch":
        # Se ambos vieram no PATCH, valida o conjunto completo
        if self.data_envio is not None and self.hora_envio is not None:
            if datetime.combine(self.data_envio, self.hora_envio) > datetime.now():
                raise ValueError("A data e hora de envio não podem ser maiores que o momento atual.")
        # Se veio apenas a hora no PATCH, compara com o horário atual caso a data no banco possa ser hoje
        elif self.hora_envio is not None and self.data_envio is None:
            if self.hora_envio > datetime.now().time():
                raise ValueError("A hora de envio não pode ser maior que a hora atual.")
        return self

@router.get("") #metodo para listar todos os avisos
def listar_avisos():
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("select id_aviso, cpf_usuario, id_objeto, data_envio, hora_envio, descricao_aviso, status, tipo from aviso order by id_aviso;")
        resultado = []
        avisos = cur.fetchall()
        for a in avisos:
            resultado.append({"id" : a[0], "cpf_usuario" : a[1], "id_objeto" : a[2], "data_envio" : a[3], "hora_envio" : a[4], "descricao" : a[5], "status" : a[6], "tipo" : a[7]})
        cur.close()
        return {"avisos" : resultado}
    finally:
        conn.close()

@router.get("/{id_aviso}") # metodo para buscar um aviso pelo id
def buscar_aviso(id_aviso: int = Path(gt=0)):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("select id_aviso, cpf_usuario, id_objeto, data_envio, hora_envio, descricao_aviso, status, tipo from aviso where id_aviso = %s;", (id_aviso,))
        aviso = cur.fetchone()
        if aviso is None:
            raise HTTPException(status_code=404, detail="ID inexistente")
        cur.close()
        return {"id" : aviso[0], "cpf_usuario" : aviso[1], "id_objeto" : aviso[2], "data_envio" : aviso[3], "hora_envio" : aviso[4], "descricao" : aviso[5], "status" : aviso[6], "tipo" : aviso[7]}
    finally:
        conn.close()

@router.post("", status_code=201) # metodo para criar um novo aviso
def criar_aviso(aviso: Aviso):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("insert into aviso (cpf_usuario, id_objeto, data_envio, hora_envio, descricao_aviso, status, tipo) values (%s, %s, %s, %s, %s, %s, %s) returning id_aviso;", (aviso.cpf_usuario, aviso.id_objeto, aviso.data_envio, aviso.hora_envio, aviso.descricao, aviso.status, aviso.tipo))
        id_aviso = cur.fetchone()[0]
        conn.commit()
        cur.close()
        return {"id" : id_aviso, "cpf_usuario" : aviso.cpf_usuario, "id_objeto" : aviso.id_objeto, "data_envio" : aviso.data_envio, "hora_envio" : aviso.hora_envio, "descricao" : aviso.descricao, "status" : aviso.status, "tipo" : aviso.tipo}
    finally:
        conn.close()

@router.put("/{id_aviso}") # metodo para atualizar um aviso existente
def atualizar_aviso(aviso: Aviso, id_aviso: int = Path(gt=0)):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("update aviso set cpf_usuario = %s, id_objeto = %s, data_envio = %s, hora_envio = %s, descricao_aviso = %s, status = %s, tipo = %s where id_aviso = %s;", (aviso.cpf_usuario, aviso.id_objeto, aviso.data_envio, aviso.hora_envio, aviso.descricao, aviso.status, aviso.tipo, id_aviso))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="ID inexistente")
        conn.commit()
        cur.close()
        return {"id" : id_aviso, "cpf_usuario" : aviso.cpf_usuario, "id_objeto" : aviso.id_objeto, "data_envio" : aviso.data_envio, "hora_envio" : aviso.hora_envio, "descricao" : aviso.descricao, "status" : aviso.status, "tipo" : aviso.tipo}
    finally:
        conn.close()

@router.patch("/{id_aviso}") # metodo para atualizar parcialmente um aviso
def atualizar_parcial_aviso(aviso: AvisoPatch, id_aviso: int = Path(gt=0)):
    COLUNAS = {"cpf_usuario": "cpf_usuario", "id_objeto": "id_objeto", "data_envio": "data_envio", "hora_envio": "hora_envio", "descricao": "descricao_aviso", "status": "status", "tipo": "tipo"}
    NOTNULL_COLUMNS = {"cpf_usuario": "cpf_usuario", "id_objeto": "id_objeto", "status": "status", "tipo": "tipo", "data_envio": "data_envio", "hora_envio": "hora_envio"}
    dados = aviso.model_dump(exclude_unset=True)
    if not dados:
        raise HTTPException(status_code=422, detail="Informe pelo menos um campo para atualizar.")
    for campo in NOTNULL_COLUMNS:
        if campo in dados and dados[campo] is None:
            raise HTTPException(status_code=422, detail=f"O campo {campo} não pode ser nulo.")
    set_clause = ", ".join(f"{COLUNAS[campo]} = %s" for campo in dados)
    valores = list(dados.values()) + [id_aviso]

    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(f"update aviso set {set_clause} where id_aviso = %s returning id_aviso, cpf_usuario, id_objeto, data_envio, hora_envio, descricao_aviso, status, tipo;", valores)
        a = cur.fetchone()
        if a is None:
            raise HTTPException(status_code=404, detail="ID inexistente")
        conn.commit()
        cur.close()
        return {"id" : a[0], "cpf_usuario" : a[1], "id_objeto" : a[2], "data_envio" : a[3], "hora_envio" : a[4], "descricao" : a[5], "status" : a[6], "tipo" : a[7]}
    finally:
        conn.close()

@router.delete("/{id_aviso}") # metodo para deletar um aviso existente
def deletar_aviso(id_aviso: int = Path(gt=0)):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("delete from aviso where id_aviso = %s;", (id_aviso,))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="ID inexistente")
        conn.commit()
        cur.close()
        return {"mensagem" : f"Aviso com ID {id_aviso} deletado com sucesso"}
    except ForeignKeyViolation:
        conn.rollback()
        raise HTTPException(status_code=409, detail="Não é possível deletar o aviso, pois existem objetos associados a ele.")
    finally:
        conn.close()