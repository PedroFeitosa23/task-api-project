# API REST de Gerenciamento de Tarefas com Autenticação JWT

API REST desenvolvida em Python (Flask) para gerenciamento de tarefas, com autenticação segura via JWT e controle de acesso por usuário. Projeto de portfólio focado em boas práticas de back-end: autenticação, persistência de dados e segurança da informação.

## Funcionalidades

- Registro e login de usuários com senhas protegidas por hash (nunca armazenadas em texto puro)
- Autenticação via JSON Web Token (JWT), com expiração de 2 horas
- CRUD completo de tarefas (criar, listar, buscar, atualizar, remover)
- Controle de acesso: cada usuário só visualiza e manipula as próprias tarefas
- Persistência com SQLite usando SQL puro (sem ORM), para demonstrar domínio direto da linguagem SQL

## Tecnologias utilizadas

- **Python 3** — linguagem principal
- **Flask** — framework web para construção da API
- **SQLite** — banco de dados relacional embutido
- **PyJWT** — geração e validação de tokens JWT
- **Werkzeug (security)** — hash seguro de senhas

## Estrutura do projeto

```
task-api-project/
├── app.py              # Código principal da API
├── requirements.txt    # Dependências do projeto
├── .gitignore
└── README.md
```

## Como executar localmente

```bash
# 1. Clone o repositório
git clone https://github.com/SEU_USUARIO/task-api-project.git
cd task-api-project

# 2. Crie um ambiente virtual (recomendado)
python3 -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate

# 3. Instale as dependências
pip install -r requirements.txt

# 4. Rode a aplicação
python3 app.py
```

A API sobe em `http://127.0.0.1:5000`.

## Endpoints

| Método | Rota                     | Autenticação | Descrição                          |
|--------|--------------------------|:------------:|-------------------------------------|
| GET    | `/api/status`            | Não          | Verifica se a API está no ar        |
| POST   | `/api/registrar`         | Não          | Cria um novo usuário                |
| POST   | `/api/login`             | Não          | Autentica e retorna um token JWT    |
| POST   | `/api/tarefas`           | Sim          | Cria uma nova tarefa                |
| GET    | `/api/tarefas`           | Sim          | Lista as tarefas do usuário logado  |
| GET    | `/api/tarefas/<id>`      | Sim          | Busca uma tarefa específica         |
| PUT    | `/api/tarefas/<id>`      | Sim          | Atualiza uma tarefa                 |
| DELETE | `/api/tarefas/<id>`      | Sim          | Remove uma tarefa                   |

Rotas autenticadas exigem o header:
```
Authorization: Bearer <seu_token_jwt>
```

## Exemplo de uso (via curl)

**1. Registrar usuário**
```bash
curl -X POST http://127.0.0.1:5000/api/registrar \
  -H "Content-Type: application/json" \
  -d '{"username": "pedro", "password": "senha123"}'
```

**2. Login (retorna o token)**
```bash
curl -X POST http://127.0.0.1:5000/api/login \
  -H "Content-Type: application/json" \
  -d '{"username": "pedro", "password": "senha123"}'
```

**3. Criar uma tarefa**
```bash
curl -X POST http://127.0.0.1:5000/api/tarefas \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer SEU_TOKEN_AQUI" \
  -d '{"title": "Estudar Flask", "description": "Terminar o projeto de portfólio"}'
```

**4. Listar tarefas**
```bash
curl http://127.0.0.1:5000/api/tarefas \
  -H "Authorization: Bearer SEU_TOKEN_AQUI"
```

## Decisões técnicas e conceitos aplicados

- **Hash de senha (Werkzeug/PBKDF2):** senhas nunca são armazenadas em texto puro, mitigando risco em caso de vazamento do banco.
- **JWT com expiração:** tokens expiram após 2 horas, reduzindo a janela de uso indevido caso um token seja comprometido.
- **Isolamento de dados por usuário:** todas as consultas de tarefas filtram por `user_id`, impedindo que um usuário acesse ou modifique dados de outro (princípio de menor privilégio).
- **SQL puro:** uso direto de `sqlite3` e queries parametrizadas (evitando SQL Injection) para reforçar domínio de banco de dados relacional.

## Possíveis melhorias futuras

- Migrar para PostgreSQL em ambiente de produção
- Adicionar testes automatizados (pytest)
- Documentação interativa com Swagger/OpenAPI
- Deploy em nuvem (Google Cloud Run ou Render)

---

Desenvolvido por **Pedro André Feitosa** como projeto de portfólio pessoal.
