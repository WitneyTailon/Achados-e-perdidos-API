from fastapi import FastAPI
from database import get_connection
from routers import categoria, lugar, curso, cargo, objeto, usuario, aviso, solicitacao_retirada, comprovante_propriedade, aluno, funcionarios, gerente_achados_e_perdidos, devolucao

app = FastAPI(
    title="API de Achados e Perdidos",
    description="API para gerenciamento de achados e perdidos.",
)
app.include_router(categoria.router)
app.include_router(lugar.router)
app.include_router(curso.router)
app.include_router(cargo.router)
app.include_router(objeto.router)
app.include_router(usuario.router)
app.include_router(aviso.router)
app.include_router(solicitacao_retirada.router)
app.include_router(comprovante_propriedade.router)
app.include_router(aluno.router)
app.include_router(funcionarios.router)
app.include_router(gerente_achados_e_perdidos.router)
app.include_router(devolucao.router)

@app.get("/")
def raiz():
    return {"mensagem": "API de Achados e Perdidos."}