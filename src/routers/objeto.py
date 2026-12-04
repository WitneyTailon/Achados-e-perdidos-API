from typing import Optional
from fastapi import APIRouter, HTTPException, Path
from pydantic import BaseModel, Field
from psycopg2.errors import ForeignKeyViolation
from database import get_connection

router = APIRouter(prefix="/objetos", tags=["Objetos"])

class Objeto(BaseModel):
    id_categoria: int = Field(gt=0, examples=[1])
    id_lugar: int = Field(gt=0, examples=[2])
    nome: str = Field(min_length=2, max_length=100, examples=["Fone de ouvido"])
    descricao: Optional[str] = Field(default=None, max_length=255, examples=["Fone de ouvido de cor verde, em ótimo estado"])

class ObjetoPatch(BaseModel):
    id_categoria: Optional[int] = Field(default=None, gt=0, examples=[1])
    id_lugar: Optional[int] = Field(default=None, gt=0, examples=[3])
    nome: Optional[str] = Field(default=None, min_length=2, max_length=100, examples=["Fone de ouvido Bluetooth"])
    descricao: Optional[str] = Field(default=None, max_length=255, examples=["Encontrado próximo à bancada 4"])

@router.get("") #metodo para listar todos os lugares
def listar_objetos():
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("select o.id_objeto, o.id_categoria, o.id_lugar, o.nome_objeto, o.descricao_objeto, c.nome_categoria, l.nome_lugar from objeto o join categoria c on o.id_categoria = c.id_categoria join lugar l on o.id_lugar = l.id_lugar order by o.id_objeto;")
        resultado = []
        objetos = cur.fetchall()
        for o in objetos:
            resultado.append({"id" : o[0], "id_categoria" : o[1], "id_lugar" : o[2], "nome" : o[3], "descricao" : o[4], "nome_categoria" : o[5], "nome_lugar" : o[6]})
        cur.close()
        return {"objetos" : resultado}
    finally:
        conn.close()

@router.get("/{id_objeto}") # metodo para buscar um lugar pelo id
def buscar_objeto(id_objeto: int = Path(gt=0)):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("select o.id_objeto, o.id_categoria, o.id_lugar, o.nome_objeto, o.descricao_objeto, c.nome_categoria, l.nome_lugar from objeto o join categoria c on o.id_categoria = c.id_categoria join lugar l on o.id_lugar = l.id_lugar where o.id_objeto = %s;", (id_objeto,))
        objeto = cur.fetchone()
        if objeto is None:
            raise HTTPException(status_code=404, detail="ID inexistente")
        cur.close()
        return {"id" : objeto[0], "id_categoria" : objeto[1], "id_lugar" : objeto[2], "nome" : objeto[3], "descricao" : objeto[4], "nome_categoria" : objeto[5], "nome_lugar" : objeto[6]}
    finally:
        conn.close()

@router.post("", status_code=201) # metodo para criar um novo lugar
def criar_objeto(objeto: Objeto):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("insert into objeto (id_categoria, id_lugar, nome_objeto, descricao_objeto) values (%s, %s, %s, %s) returning id_objeto;", (objeto.id_categoria, objeto.id_lugar, objeto.nome, objeto.descricao))
        id_objeto = cur.fetchone()[0]
        conn.commit()
        cur.close()
        return {"id" : id_objeto, "id_categoria" : objeto.id_categoria, "id_lugar" : objeto.id_lugar, "nome" : objeto.nome, "descricao" : objeto.descricao}
    except ForeignKeyViolation:
        conn.rollback()
        raise HTTPException(status_code=422, detail="Não é possível criar o objeto, pois a categoria ou o lugar informado não existem.")
    finally:
        conn.close()

@router.put("/{id_objeto}") # metodo para atualizar um lugar existente
def atualizar_objeto(objeto: Objeto , id_objeto: int = Path(gt=0)):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("update objeto set id_categoria = %s, id_lugar = %s, nome_objeto = %s, descricao_objeto = %s where id_objeto = %s;", (objeto.id_categoria, objeto.id_lugar, objeto.nome, objeto.descricao, id_objeto))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="ID inexistente")
        conn.commit()
        cur.close()
        return {"id" : id_objeto, "id_categoria" : objeto.id_categoria, "id_lugar" : objeto.id_lugar, "nome" : objeto.nome, "descricao" : objeto.descricao}
    except ForeignKeyViolation:
        conn.rollback()
        raise HTTPException(status_code=422, detail="Não é possível atualizar o objeto, pois a categoria ou o lugar informado não existem.")
    finally:
        conn.close()

@router.patch("/{id_objeto}") # metodo para atualizar parcialmente um objeto
def atualizar_parcial_objeto(objeto: ObjetoPatch , id_objeto: int = Path(gt=0)):
    COLUNAS = {"id_categoria": "id_categoria", "id_lugar": "id_lugar", "nome": "nome_objeto", "descricao": "descricao_objeto"}
    NOTNULL_COLUMNS = {"id_categoria": "id_categoria", "id_lugar": "id_lugar", "nome": "nome_objeto"}
    dados = objeto.model_dump(exclude_unset=True)
    if not dados:
        raise HTTPException(status_code=422, detail="Informe pelo menos um campo para atualizar.")
    for campo in NOTNULL_COLUMNS:
        if campo in dados and dados[campo] is None:
            raise HTTPException(status_code=422, detail=f"O campo {campo} não pode ser nulo.")

    set_clause = ", ".join(f"{COLUNAS[campo]} = %s" for campo in dados)
    valores = list(dados.values()) + [id_objeto]
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(f"update objeto set {set_clause} where id_objeto = %s returning id_objeto, id_categoria, id_lugar, nome_objeto, descricao_objeto;", valores)
        o = cur.fetchone()
        if o is None:
            raise HTTPException(status_code=404, detail="ID inexistente")
        conn.commit()
        cur.close()
        return {"id" : o[0], "id_categoria" : o[1], "id_lugar" : o[2], "nome" : o[3], "descricao" : o[4]}
    except ForeignKeyViolation:
        conn.rollback()
        raise HTTPException(status_code=422, detail="Não é possível atualizar o objeto, pois a categoria ou o lugar informado não existem.")
    finally:
        conn.close()

@router.delete("/{id_objeto}") # metodo para deletar um lugar existente
def deletar_objeto(id_objeto: int = Path(gt=0)):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("delete from objeto where id_objeto = %s;", (id_objeto,))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="ID inexistente")
        conn.commit()
        cur.close()
        return {"mensagem" : f"Objeto com ID {id_objeto} deletado com sucesso"}
    except ForeignKeyViolation:
        conn.rollback()
        raise HTTPException(status_code=409, detail="Não é possível deletar o objeto, pois existem registros associados a ele em aviso, solicitação de retirada, ou devolução.")
    finally:
        conn.close()