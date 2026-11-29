# Achados-e-perdidos-API

API para o sistema de achados e perdidos de um campus universitário (SIGAP), desenvolvida como Entrega 4 (Aplicação Final) da disciplina QXD0011 – Fundamentos de Banco de Dados, na UFC Quixadá, com o professor Francisco Victor da Silva Pinheiro.

A API se conecta ao banco de dados PostgreSQL das entregas anteriores e implementa as operações básicas de CRUD (Create, Read, Update e Delete).

## Sobre o sistema

O SIGAP organiza o ciclo de um objeto perdido no campus: o aviso de que um objeto foi encontrado, a solicitação de retirada feita por quem se diz dono, a comprovação de propriedade e a devolução realizada pelo responsável.

Principais entidades do banco: Usuário (Aluno e Funcionário), Gerente_Achados_e_Perdidos, Cargo, Curso, Objeto, Categoria, Lugar, Aviso, Solicitação_Retirada, Comprovante_propriedade e Devolução.

## Tecnologias

- Python
- FastAPI
- PostgreSQL
- psycopg2
- python-dotenv

## Como executar

1. Clone o repositório e entre na pasta do projeto:
   ```bash
   git clone https://github.com/WitneyTailon/Achados-e-perdidos-API.git
   cd Achados-e-perdidos-API
   git checkout implementacao
   ```

2. Crie e ative o ambiente virtual:
   ```bash
   python -m venv .venv
   .venv\Scripts\activate
   ```

3. Instale as dependências:
   ```bash
   pip install -r requirements.txt
   ```

4. Crie um arquivo `.env` na raiz do projeto com os dados do seu banco:
   ```
   DB_HOST=localhost
   DB_PORT=5432
   DB_NAME=nome_do_banco
   DB_USER=seu_usuario
   DB_PASSWORD=sua_senha
   ```

5. Execute a API:
   ```bash
   uvicorn main:app --reload --app-dir src
   ```

6. Acesse a documentação interativa em `http://127.0.0.1:8000/docs`.
