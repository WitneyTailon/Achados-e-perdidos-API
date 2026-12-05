# Achados-e-perdidos-API

API para o sistema de achados e perdidos de um campus universitário (SIGAP), desenvolvida como Entrega 4 (Aplicação Final) da disciplina QXD0011 – Fundamentos de Banco de Dados, na UFC Quixadá, com o professor Francisco Victor da Silva Pinheiro.

A API se conecta ao banco de dados PostgreSQL das entregas anteriores e implementa as operações completas de CRUD (`GET`, `POST`, `PUT`, `PATCH` e `DELETE`) para todas as entidades do sistema.

## Sobre o sistema

O SIGAP organiza o ciclo de um objeto perdido no campus: o aviso de que um objeto foi encontrado ou perdido, a solicitação de retirada feita por quem reivindica a posse, a comprovação de propriedade e a devolução realizada pelo gerente responsável.

Entidades contempladas na API:
- **Usuários e especializações:** `Usuario`, `Aluno`, `Funcionario` e `Gerente_Achados_e_Perdidos`
- **Tabelas de apoio:** `Curso`, `Cargo`, `Categoria` e `Lugar`
- **Núcleo e fluxo operacional:** `Objeto`, `Aviso`, `Solicitacao_Retirada`, `Comprovante_Propriedade` e `Devolucao`

## Tecnologias

- Python
- FastAPI
- Pydantic
- PostgreSQL
- psycopg2
- python-dotenv

## Estrutura do projeto

```text
Achados-e-perdidos-API/
├── sql/
│   ├── ddl.sql          # Criação das tabelas, tipos ENUM e restrições de integridade
│   └── dml.sql          # Carga inicial de dados para testes
├── src/
│   ├── main.py          # Configuração principal da aplicação FastAPI
│   ├── database.py      # Conexão com o banco de dados PostgreSQL
│   └── ...              # Routers e schemas Pydantic de cada entidade
├── requirements.txt
└── README.md
```

## Como executar

1. Clone o repositório e entre na pasta do projeto:
   ```bash
   git clone [https://github.com/WitneyTailon/Achados-e-perdidos-API.git](https://github.com/WitneyTailon/Achados-e-perdidos-API.git)
   cd Achados-e-perdidos-API
   ```

2. Crie o banco de dados no PostgreSQL e execute o script de estrutura disponível em `sql/ddl.sql` (e, opcionalmente, `sql/dml.sql` para popular dados iniciais).

3. Crie e ative o ambiente virtual:
   ```bash
   python -m venv .venv
   # Windows:
   .venv\Scripts\activate
   # Linux/macOS:
   source .venv/bin/activate
   ```

4. Instale as dependências:
   ```bash
   pip install -r requirements.txt
   ```

5. Crie um arquivo `.env` na raiz do projeto com os dados do seu banco:
   ```env
   DB_HOST=localhost
   DB_PORT=5432
   DB_NAME=nome_do_banco
   DB_USER=seu_usuario
   DB_PASSWORD=sua_senha
   ```

6. Execute a API:
   ```bash
   uvicorn main:app --reload --app-dir src
   ```

7. Acesse a documentação interativa em `http://127.0.0.1:8000/docs`.