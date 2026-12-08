# SiteBio — Plataforma educacional de Biologia (IFRN)

Projeto final de PPI Biologia IFRN. Site em Flask com conteúdos de Biologia, quizzes, plano de estudos e área administrativa.

## Perfis e funcionalidades

- **Estudante:** entra pelo **SUAP**. Vê conteúdos, faz quizzes com resultados salvos (ao enviar, vê as respostas e pode refazer do zero quando quiser), consulta *meus erros*, monta o plano de estudos com horários e envia feedback e dúvidas.
- **Público externo:** cadastra-se com e-mail e senha (com confirmação por código enviado ao e-mail). Vê conteúdos, faz quizzes sem salvar resultados e envia feedback.
- **Administrador:** cadastra-se e entra com **e-mail, senha e código de administrador** (definido no `.env`). Gerencia conteúdos (editor de texto visual, com imagens no meio do texto), imagens, quizzes, páginas fixas, dúvidas e feedbacks publicáveis, visualiza usuários e apaga (público externo e estudantes). Cada conteúdo mostra quem o publicou, e o painel avisa sobre novidades de outros administradores.

### Como cada perfil entra

| Perfil | Como entra | Observação |
|---|---|---|
| Estudante | Botão **Entrar com SUAP** | Vínculo `Aluno` no SUAP. Conta criada automaticamente no primeiro acesso. |
| Administrador | E-mail e senha, marcando **Administrador** e informando o código | Cadastro em `/cadastro`, escolhendo o perfil Administrador. |
| Público externo | E-mail e senha | Cadastro em `/cadastro`, com confirmação por e-mail. |

## Estrutura

```text
SiteBio/
├── config.py                 # configurações carregadas do ambiente (.env)
├── .env.example              # modelo das variáveis (copie para .env)
├── .gitignore
├── run.py
├── pyproject.toml            # entrypoint para a Vercel (app:app)
├── requirements.txt          # dependências para rodar LOCALMENTE (inclui MySQL)
├── requirements.producao.txt # dependências para PRODUÇÃO (Supabase/Vercel)
├── scripts/
│   └── adicionar_palavrao.py # gera o hash de uma palavra para o filtro de obscenidades
├── migrations/               # Flask-Migrate 
├── theme/                    # SCSS do tema (Bootstrap); compila para app/static/css/styles.css
└── app/
    ├── __init__.py           # cria o app e registra os Blueprints
    ├── constantes.py         # perfis, temas, páginas fixas e menu
    ├── hooks.py              # login obrigatório, variáveis de template e páginas de erro
    ├── template_filters.py   # filtros Jinja (data_br, censurar, ...)
    ├── utils.py              # perfis_permitidos, exigir_csrf, recente, pagina_inicial
    ├── routes/               # um Blueprint por área do site
    │   ├── acesso.py         # login, login SUAP, cadastro (com confirmação do e-mail), sair, recuperar senha
    │   ├── conteudo.py       # modalidades e páginas de conteúdo
    │   ├── quiz.py           # quizzes, meus erros, plano de estudos
    │   ├── perfil.py         # ver/editar(somente admin e pub)/excluir o próprio cadastro
    │   ├── feedback.py       # feedbacks, dúvidas e contato com o admin
    │   ├── admin.py          # conteúdos, imagens, respostas, feedbacks publicáveis e usuários
    │   ├── admin_quiz.py     # quizzes do admin
    │   └── admin_pagina.py   # edição das páginas fixas
    ├── forms/                # formulários (Flask-WTF) e validadores compartilhados (Email, Codigo)
    ├── models/               # um arquivo por model
    ├── services/             # regras de negócio (classes em PascalCase; módulos de funções em minúsculo)
    │   ├── AuthService.py    # comunicação com o SUAP 
    │   ├── UsuarioService.py # cadastro, autenticação, código de administrador e entrada via SUAP
    │   ├── DBRepository.py   # persistência via SQLAlchemy (funciona em MySQL, PostgreSQL e SQLite)
    │   ├── filtro.py         # filtro de palavras obscenas (tem_palavrao, censurar, bloquear_se_palavrao)
    │   ├── imagem_texto.py   # imagens no meio do texto (converte a figura do editor em [imagem N] e vice-versa)
    │   └── mensagens_email.py # textos dos e-mails
    ├── static/               # css, js, imagens e uploads
    └── templates/
        ├── admin/
        ├── auth/
        ├── conteudo/
        ├── quiz/
        └── shared/
```

## Qual banco usar

O projeto aceita três bancos, escolhidos pela variável `CURRENT_DATABASE` no `.env`:

| `CURRENT_DATABASE` | Quando usar | Variáveis necessárias |
|---|---|---|
| `mysql` (padrão) | Rodar no seu computador com MySQL | `SITEBIO_DATABASE_URL` (ou `DB_*`) |
| `sqlite` | Teste rápido local, sem instalar nada | nenhuma (cria `sitebio.db`) |
| `postgresql` | Produção no **Supabase** (e Vercel) | `DB_USERNAME`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`, `DB_NAME` |

> **Atenção:** se `CURRENT_DATABASE` não for definida, o sistema assume **MySQL**. Na Vercel, defina `CURRENT_DATABASE=postgresql`. Com `postgresql`, se faltar alguma variável `DB_*`, o sistema não inicia e informa quais faltam.

## Como instalar e executar (local)

Requisitos: Python 3.10+ e, se usar MySQL, MySQL em execução.

1. (Só MySQL) Crie o banco:

```sql
CREATE DATABASE sitebio CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

2. Crie e ative o ambiente virtual:

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
source .venv/bin/activate     # Linux/macOS
```

3. Instale as dependências **locais**:

```bash
pip install -r requirements.txt
```

4. Copie `.env.example` para `.env` e ajuste. Exemplo para MySQL local:

```text
CURRENT_DATABASE=mysql
SITEBIO_DATABASE_URL=mysql+pymysql://root:SUA_SENHA@localhost/sitebio
SITEBIO_ADMIN_CODIGO=um-codigo-secreto
```

5. Crie as tabelas. A pasta `migrations/` **já vem com as versões**, então basta aplicar (não rode `db init` nem `db migrate` na primeira vez):

```bash
python -m flask --app run.py db upgrade
```

6. Inicie o sistema:

```bash
python run.py
```

Abra http://127.0.0.1:5000.

**Importante:** não existe usuário de teste criado automaticamente. Para criar o primeiro administrador, defina `SITEBIO_ADMIN_CODIGO` no `.env`, abra `/cadastro`, escolha o perfil **Administrador** e informe o código (veja *Contas de administrador*). Sem esse código definido, o acesso de administrador fica desativado.

## Publicação com Supabase e Vercel

Na Vercel, cadastre as mesmas variáveis do `.env` (com `CURRENT_DATABASE=postgresql` e `SITEBIO_COOKIE_SECURE=1`) e rode `python -m flask --app run.py db upgrade` uma vez, na sua máquina, apontando para o banco do Supabase.


**Limitação importante — imagens enviadas:** as imagens enviadas pelo administrador são gravadas em `app/static/uploads/`. Na Vercel o disco é temporário (e somente leitura em produção), então essas imagens **podem não ser salvas ou podem desaparecer**. Os dados do banco (Supabase) ficam seguros; as imagens não. Para uso real, o ideal é guardá-las em um serviço de armazenamento, como o Supabase Storage.

## Dependências (dois arquivos)

- `requirements.txt`: uso **local** (desenvolvimento). Inclui `PyMySQL` e `psycopg2-binary`, para você poder escolher MySQL, SQLite ou PostgreSQL.
- `requirements.producao.txt`: uso em **produção** (Supabase/Vercel). Só o necessário para PostgreSQL.

## Configuração (.env)

| Variável | Finalidade |
|---|---|
| `SITEBIO_SECRET_KEY` | chave secreta das sessões; use um valor aleatório forte |
| `SITEBIO_ADMIN_CODIGO` | código universal de administrador (cadastro, login e alteração do cadastro de admins). Se vazio, as contas de administrador ficam desativadas |
| `SITEBIO_SESSAO_MINUTOS` | minutos de inatividade até a sessão expirar (padrão 30) |
| `SITEBIO_COOKIE_SECURE` | use `1` somente quando o site estiver publicado com HTTPS |
| `SUAP_CLIENT_ID` / `SUAP_CLIENT_SECRET` | credenciais do aplicativo OAuth2 cadastrado no SUAP (login dos estudantes) |
| `SUAP_URL` | endereço do SUAP (padrão `https://suap.ifrn.edu.br`) |
| `CURRENT_DATABASE` | `mysql` (padrão), `sqlite` ou `postgresql` |
| `SITEBIO_DATABASE_URL` | URL de conexão MySQL (usada quando não há `DB_HOST`) |
| `DB_USERNAME`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`, `DB_NAME` | dados do banco (obrigatórios no PostgreSQL/Supabase; opcionais no MySQL) |
| `SITEBIO_SMTP_HOST` | servidor SMTP; vazio mantém envio em modo de desenvolvimento |
| `SITEBIO_SMTP_PORT` | porta SMTP (padrão 587) |
| `SITEBIO_SMTP_USUARIO` | conta remetente |
| `SITEBIO_SMTP_SENHA` | senha de app/SMTP |
| `SITEBIO_EMAIL_REMETENTE` | remetente opcional; por padrão usa o usuário SMTP |

Nunca envie o arquivo `.env` para GitHub ou compartilhe sua senha do banco ou o código de administrador. Se uma senha real já foi incluída em um ZIP ou repositório, altere-a no banco.



## Banco de dados e migrations

As tabelas são criadas **somente** pelo Flask-Migrate (o app não chama `db.create_all()`). A pasta `migrations/` já vem com três versões: a criação inicial, a do login SUAP e a que passou o administrador para o código universal. Para criar ou atualizar o banco:

```bash
python -m flask --app run.py db upgrade
```

Sempre que alterar um model:

```bash
python -m flask --app run.py db migrate -m "descreva a alteração"
python -m flask --app run.py db upgrade
```

**Banco que já tem as tabelas** (criado antes pelo `create_all`): rode `python -m flask --app run.py db stamp head` em vez do `upgrade`, para não tentar recriar tabelas que já existem.

> **Nota:** a tabela `matriculas_autorizadas` (criada pela segunda migration, do tempo em que o administrador entrava pelo SUAP) continua existindo no banco, mas não é mais usada pelo sistema. A terceira migration não a remove.

## E-mail

O e-mail é usado para **confirmar o cadastro** (código de 6 números, válido por 15 minutos: só depois de digitá-lo a conta é criada, o que garante que o e-mail existe), recuperar a senha e avisar sobre respostas. Sem `SITEBIO_SMTP_HOST`, o envio real fica desativado e as mensagens (incluindo o código) são registradas no terminal; nesse modo **não há verificação real** de que o e-mail existe. Para Gmail, configure SMTP com uma senha de app:

```text
SITEBIO_SMTP_HOST=smtp.gmail.com
SITEBIO_SMTP_PORT=587
SITEBIO_SMTP_USUARIO=seuemail@gmail.com
SITEBIO_SMTP_SENHA=sua_senha_de_app
```


## Sobre a organização

- **Rotas:** divididas em Blueprints por área (`app/routes/`). Os nomes dos endpoints levam o prefixo do Blueprint (ex.: `url_for('acesso.auth')`, `url_for('admin.admin')`).
- **Regras de negócio:** ficam nos `services/` (login pelo SUAP, validação do cadastro, leitura/validação dos formulários de quiz e de páginas, textos de e-mail). As rotas cuidam só de receber a requisição e devolver a resposta.
- **Services:** os métodos são `@staticmethod`/`@classmethod`; use `UsuarioService.buscar_por_id(...)` direto, sem instanciar e sem criar apelidos (`servico = ...`).
- **Persistência:** o `DBRepository` usa só o SQLAlchemy, então funciona igual em MySQL, PostgreSQL (Supabase) e SQLite.
- **Filtro de palavrão:** as rotas que recebem texto livre (feedback, resposta do admin, contato) usam a mesma função, `filtro.bloquear_se_palavrao(...)`.
- **Páginas fixas:** a lista fica em `PAGINAS_FIXAS` e `MENU_CONTEUDOS` (`app/constantes.py`), mais `BLOCOS`/`SEMANA` em `PlanoService` e, para uma página nova, a rota e o template. Os nomes das páginas devem ser iguais em todos esses lugares.
- **Cadastro em dois passos (público externo e administrador):** `/cadastro` valida os dados (e o código, no caso do administrador) e envia o código por e-mail; `/cadastro/confirmar` cria a conta. Os dados pendentes ficam em `verificacoes_email` (senha já em hash).
- **Convenção de nomes em `services/`:** arquivos com uma classe em PascalCase (`QuizService.py`, `DBRepository.py`); módulos de funções em minúsculo (`filtro.py`, `sanitizar.py`, `mensagens_email.py`).
- **Logs:** o modo de desenvolvimento do e-mail (sem SMTP) e os erros de envio usam o `logging` do Flask.
- **Tema visual:** o CSS (`app/static/css/styles.css`) é gerado a partir do SCSS em `theme/` (baseado no Start Bootstrap — Business Casual, licença MIT). Para alterar o visual, edite o SCSS e recompile:

```bash
cd theme
npm install
npm run build:css
```

## Contas de administrador

O administrador **não entra pelo SUAP**: usa **e-mail, senha e o código de administrador** definido em `SITEBIO_ADMIN_CODIGO`.

- **Criar a conta:** em `/cadastro`, escolha o perfil *Administrador*, informe nome, e-mail, senha e o código. O e-mail é confirmado por um código enviado à caixa de entrada, como no cadastro do público externo.
- **Entrar:** na tela de login, marque *Administrador* e informe e-mail, senha e o código. Quem é administrador não consegue entrar marcando *Público externo*, e vice-versa.
- **Alterar o próprio cadastro:** além da senha atual, o administrador precisa informar o código.
- **Excluir a própria conta:** não é possível se for o único administrador; crie outro antes.
- **Pelo painel**, o administrador exclui contas de estudantes e do público externo, mas não contas de outros administradores.
- **Sem `SITEBIO_ADMIN_CODIGO`** no `.env`, o cadastro e o login de administradores ficam desativados.

## Editor de texto visual e imagens no meio do texto

- O administrador escreve direto na caixa de texto, sem código: Enter cria um novo parágrafo. Nas páginas fixas há botões de negrito, itálico, lista e link; as partes (título + texto) podem ser movidas ou inseridas logo abaixo de outra.
- Para colocar uma imagem **no meio do texto**: clique no lugar desejado e use **Inserir imagem**, escolhendo a miniatura. A imagem aparece de verdade na caixa de edição; para tirá-la, clique no ×. Imagens não colocadas no texto aparecem **centralizadas** no final.
- Por baixo dos panos, a figura é gravada como `[imagem N]` (N = posição da imagem na lista), então o site público e o banco continuam iguais. Ao remover uma imagem, ela some do texto e as seguintes são renumeradas automaticamente.
- O envio e a remoção de imagens acontecem sem recarregar a página, então o texto digitado não se perde (código em `static/js/editor-visual.js`).
- Cada imagem tem no máximo 5 MB e deve ser PNG, JPG, GIF ou WEBP. O limite de cada envio completo é 16 MB.

## Feedbacks publicáveis

Ao enviar um feedback ou comentário, o usuário pode marcar *Permito que o SiteBio publique esta mensagem*. Só nesse caso o administrador vê o botão **Publicar no site**; a mensagem aparece em *O que a comunidade diz* (página de modalidades) com apenas o primeiro nome do autor. Se o autor editar o texto ou retirar a autorização, a mensagem sai do ar até ser aprovada de novo.

## Plano de estudos

O estudante escolhe o **tempo por dia** (30 min a 3 h) e a **hora de início**; o plano mostra o horário de cada etapa, o total de cada dia e da semana. Dias com tema de dúvida (*Reforço*) ganham +15 min, e o domingo inclui quiz extra desses temas e até 3 conteúdos publicados recentes.