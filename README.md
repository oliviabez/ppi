# SiteBio — Plataforma educacional de Biologia (IFRN)

Projeto final de PPI Biologia IFRN. Site em Flask com conteúdos de Biologia, quizzes, plano de estudos e área administrativa.

## Perfis e funcionalidades

- **Estudante:** entra pelo **SUAP**. Vê conteúdos, faz quizzes com resultados salvos (ao enviar, vê as respostas e pode refazer do zero quando quiser), consulta *meus erros*, monta o plano de estudos com horários e envia feedback e dúvidas.
- **Público externo:** cadastra-se com e-mail e senha (com confirmação por código enviado ao e-mail). Vê conteúdos, faz quizzes sem salvar resultados e envia feedback.
- **Administrador:** entra pelo **SUAP**, desde que sua matrícula esteja na lista de autorizados. Gerencia conteúdos (editor de texto visual, com imagens no meio do texto), imagens, quizzes, páginas fixas, dúvidas, feedbacks publicáveis, matrículas autorizadas e visualiza usuários. Cada conteúdo mostra quem o publicou, e o painel avisa sobre novidades de outros administradores.

### Como cada perfil entra

| Perfil | Como entra | Observação |
|---|---|---|
| Estudante | Botão **Entrar com SUAP** | Vínculo `Aluno` no SUAP. Conta criada automaticamente no primeiro acesso. |
| Administrador | Botão **Entrar com SUAP** | A matrícula precisa estar autorizada (veja *Contas de administrador*). |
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
├── migrations/               # Flask-Migrate (já tem as versões; NÃO rode `db init`)
└── app/
    ├── __init__.py           # cria o app e registra os Blueprints
    ├── constantes.py
    ├── hooks.py              # login obrigatório, variáveis de template e páginas de erro
    ├── template_filters.py   # filtros Jinja (data_br, censurar, ...)
    ├── utils.py              # perfis_permitidos, exigir_csrf, recente, pagina_inicial
    ├── routes/               # um Blueprint por área do site
    │   ├── acesso.py         # login, login SUAP, cadastro (com confirmação do e-mail), sair, recuperar senha
    │   ├── conteudo.py       # modalidades e páginas de conteúdo
    │   ├── quiz.py           # quizzes, meus erros, plano de estudos
    │   ├── perfil.py         # ver/editar/excluir o próprio cadastro
    │   ├── feedback.py       # feedbacks, dúvidas e contato com o admin
    │   ├── admin.py          # conteúdos, imagens, respostas e matrículas autorizadas
    │   ├── admin_quiz.py     # quizzes do admin
    │   └── admin_pagina.py   # edição das páginas fixas
    ├── forms/
    │   └── validators.py     # validadores compartilhados (Email, Codigo)
    ├── models/               # um arquivo por model
    ├── services/             # regras de negócio (classes em PascalCase; módulos de funções em minúsculo)
    │   ├── AuthService.py    # comunicação com o SUAP (OAuth2)
    │   ├── MatriculaService.py # lista de matrículas autorizadas como administrador
    │   ├── DBRepository.py   # persistência via SQLAlchemy (funciona em MySQL, PostgreSQL e SQLite)
    │   ├── filtro.py         # filtro de palavras obscenas (tem_palavrao, censurar, bloquear_se_palavrao)
    │   ├── imagem_texto.py   # imagens no meio do texto (converte a figura do editor em [imagem N] e vice-versa)
    │   └── mensagens_email.py # textos dos e-mails
    ├── static/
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

> **Atenção:** se `CURRENT_DATABASE` não for definida, o sistema assume **MySQL**. Na Vercel, defina `CURRENT_DATABASE=postgresql`.

## Como instalar e executar (local)

Requisitos: Python 3.10+ e, se usar MySQL, MySQL em execução.

1. (Só MySQL) Crie o banco:

```sql
CREATE DATABASE sitebio CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

2. Crie e ative o ambiente virtual:

```bash
python -m venv .venv
.venv\Scripts\activate
```

3. Instale as dependências **locais**:

```bash
pip install -r requirements.txt
```

4. Copie `.env.example` para `.env` e ajuste. Exemplo para MySQL local:

```text
CURRENT_DATABASE=mysql
SITEBIO_DATABASE_URL=mysql+pymysql://root:SUA_SENHA@localhost/sitebio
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

**Importante:** não existe usuário de teste criado automaticamente. Para entrar como administrador, defina `SITEBIO_ADMIN_MATRICULA` no `.env` e configure o login pelo SUAP (veja *Login pelo SUAP* e *Contas de administrador*).

## Publicação com Supabase e Vercel

1. No Supabase, crie o projeto e copie os dados de conexão (usuário, senha, host, porta e nome do banco). Com o **Transaction pooler**, a porta costuma ser `6543`; confirme no painel do Supabase.
2. Na Vercel, cadastre as variáveis de ambiente do projeto (não existe `.env` lá):

```text
CURRENT_DATABASE=postgresql
DB_USERNAME=...
DB_PASSWORD=...
DB_HOST=...
DB_PORT=...
DB_NAME=...
SITEBIO_SECRET_KEY=uma-chave-aleatoria-longa
SITEBIO_COOKIE_SECURE=1
SITEBIO_ADMIN_MATRICULA=...
SUAP_CLIENT_ID=...
SUAP_CLIENT_SECRET=...
```

3. Por padrão, a Vercel instala as dependências do arquivo `requirements.txt` da raiz do projeto. Se o seu deploy for configurado para usar o `requirements.producao.txt`, tudo bem; em qualquer caso, mantenha as versões dos dois arquivos iguais (exceto o `PyMySQL`, que só é necessário com MySQL).
4. Crie as tabelas **uma vez** no banco do Supabase, rodando na sua máquina com as variáveis `DB_*` apontando para o Supabase:

```bash
python -m flask --app run.py db upgrade
```

5. O `config.py` usa `NullPool` no PostgreSQL, que é o recomendado para o pooler do Supabase.

**Limitação importante — imagens enviadas:** as imagens enviadas pelo administrador são gravadas em `app/static/uploads/`. Na Vercel o disco é temporário (e somente leitura em produção), então essas imagens **podem não ser salvas ou podem desaparecer**. Os dados do banco (Supabase) ficam seguros; as imagens não. Para uso real, o ideal é guardá-las em um serviço de armazenamento, como o Supabase Storage.

## Dependências (dois arquivos)

- `requirements.txt`: uso **local** (desenvolvimento). Inclui `PyMySQL` e `psycopg2-binary`, para você poder escolher MySQL, SQLite ou PostgreSQL.
- `requirements.producao.txt`: uso em **produção** (Supabase/Vercel). Só o necessário para PostgreSQL.

Mantenha as mesmas versões de Flask, Flask-Migrate, Flask-SQLAlchemy, Flask-WTF, SQLAlchemy e python-dotenv nos dois arquivos, para não haver diferença de comportamento entre o seu computador e a produção.

## Configuração (.env)

| Variável | Finalidade |
|---|---|
| `SITEBIO_SECRET_KEY` | chave secreta das sessões; use um valor aleatório forte |
| `SITEBIO_ADMIN_MATRICULA` | matrícula SUAP do administrador inicial (sempre autorizada e protegida) |
| `SITEBIO_SESSAO_MINUTOS` | minutos de inatividade até a sessão expirar (padrão 30) |
| `SITEBIO_COOKIE_SECURE` | use `1` somente quando o site estiver publicado com HTTPS |
| `SUAP_CLIENT_ID` / `SUAP_CLIENT_SECRET` | credenciais do aplicativo OAuth2 cadastrado no SUAP |
| `SUAP_URL` | endereço do SUAP (padrão `https://suap.ifrn.edu.br`) |
| `CURRENT_DATABASE` | `mysql` (padrão), `sqlite` ou `postgresql` |
| `SITEBIO_DATABASE_URL` | URL de conexão MySQL (usada quando não há `DB_HOST`) |
| `DB_USERNAME`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`, `DB_NAME` | dados do banco (obrigatórios no PostgreSQL/Supabase; opcionais no MySQL) |
| `SITEBIO_SMTP_HOST` | servidor SMTP; vazio mantém envio em modo de desenvolvimento |
| `SITEBIO_SMTP_PORT` | porta SMTP (padrão 587) |
| `SITEBIO_SMTP_USUARIO` | conta remetente |
| `SITEBIO_SMTP_SENHA` | senha de app/SMTP |
| `SITEBIO_EMAIL_REMETENTE` | remetente opcional; por padrão usa o usuário SMTP |

Nunca envie o arquivo `.env` para GitHub ou compartilhe sua senha do banco. Se uma senha real já foi incluída em um ZIP ou repositório, altere-a no banco.

## Login pelo SUAP

Estudantes e administradores entram pelo SUAP (OAuth2).

1. Cadastre o aplicativo no SUAP e informe o endereço de retorno: `http://127.0.0.1:5000/login/suap/callback` (local) ou o endereço do site publicado + `/login/suap/callback`.
2. Coloque `SUAP_CLIENT_ID` e `SUAP_CLIENT_SECRET` no `.env` (ou nas variáveis da Vercel).
3. O perfil é definido a cada login:
   - matrícula na lista de autorizados → **Administrador**;
   - vínculo `Aluno` → **Estudante**;
   - qualquer outro vínculo → acesso negado.
4. Nome e e-mail são atualizados com os dados do SUAP a cada entrada, e contas do SUAP não guardam senha (em *Meu cadastro* os dados são somente leitura).

Sem as credenciais do SUAP, o botão mostra o aviso "o login com o SUAP ainda não foi configurado".

## Banco de dados e migrations

As tabelas são criadas **somente** pelo Flask-Migrate (o app não chama `db.create_all()`). A pasta `migrations/` já vem com duas versões: a criação inicial e a do login SUAP/matrículas autorizadas. Para criar ou atualizar o banco:

```bash
python -m flask --app run.py db upgrade
```

Sempre que alterar um model:

```bash
python -m flask --app run.py db migrate -m "descreva a alteração"
python -m flask --app run.py db upgrade
```

**Banco que já tem as tabelas** (criado antes pelo `create_all`): rode `python -m flask --app run.py db stamp head` em vez do `upgrade`, para não tentar recriar tabelas que já existem.

Faça backup antes de aplicar migrations em um banco com dados importantes.

## E-mail

O e-mail é usado para **confirmar o cadastro do público externo** (código de 6 números: só depois de digitá-lo a conta é criada, o que garante que o e-mail existe), recuperar a senha e avisar sobre respostas. Sem `SITEBIO_SMTP_HOST`, o envio real fica desativado e as mensagens (incluindo o código) são registradas no terminal; nesse modo **não há verificação real** de que o e-mail existe. Para Gmail, configure SMTP com uma senha de app:

```text
SITEBIO_SMTP_HOST=smtp.gmail.com
SITEBIO_SMTP_PORT=587
SITEBIO_SMTP_USUARIO=seuemail@gmail.com
SITEBIO_SMTP_SENHA=sua_senha_de_app
```

## Observações de segurança e produção

- `SECRET_KEY` tem valor de desenvolvimento no código de configuração; substitua-o no `.env` (ou na Vercel).
- O servidor de desenvolvimento usa `debug=True`; não use essa opção em produção.
- Configure HTTPS e `SITEBIO_COOKIE_SECURE=1` quando publicar.
- O login por e-mail e senha (público externo) ainda não tem limitação de tentativas.
- Não há paginação nas listas administrativas nem testes automatizados.
- O administrador visualiza os usuários e pode excluir contas, mas ainda não edita seus dados.
- Os uploads ficam em `app/static/uploads/`; em hospedagem com disco temporário (como a Vercel), as imagens podem se perder (veja *Publicação com Supabase e Vercel*).

## Sobre a organização

- **Rotas:** divididas em Blueprints por área (`app/routes/`). Os nomes dos endpoints levam o prefixo do Blueprint (ex.: `url_for('acesso.auth')`, `url_for('admin.admin')`).
- **Regras de negócio:** ficam nos `services/` (login pelo SUAP, validação do cadastro, leitura/validação dos formulários de quiz e de páginas, textos de e-mail). As rotas cuidam só de receber a requisição e devolver a resposta.
- **Services:** os métodos são `@staticmethod`/`@classmethod`; use `UsuarioService.buscar_por_id(...)` direto, sem instanciar e sem criar apelidos (`servico = ...`).
- **Persistência:** o `DBRepository` usa só o SQLAlchemy, então funciona igual em MySQL, PostgreSQL (Supabase) e SQLite.
- **Filtro de palavrão:** as rotas que recebem texto livre (feedback, resposta do admin, contato) usam a mesma função, `filtro.bloquear_se_palavrao(...)`, em vez de repetir o bloco.
- **Páginas fixas:** a lista fica em `PAGINAS_FIXAS` e `MENU_CONTEUDOS` (`app/constantes.py`), mais `BLOCOS`/`SEMANA` em `PlanoService` e, para uma página nova, a rota e o template. Os nomes das páginas devem ser iguais em todos esses lugares.
- **Cadastro do público externo em dois passos:** `/cadastro` valida os dados e envia o código; `/cadastro/confirmar` cria a conta. Os dados pendentes ficam em `verificacoes_email` (senha já em hash).
- **Convenção de nomes em `services/`:** arquivos com uma classe em PascalCase (`QuizService.py`, `DBRepository.py`); módulos de funções em minúsculo (`filtro.py`, `sanitizar.py`, `mensagens_email.py`).
- **Logs:** o modo de desenvolvimento do e-mail (sem SMTP) e os erros de envio usam o `logging` do Flask.

## Contas de administrador

O administrador **não usa senha nem código**: entra pelo SUAP, e só se a matrícula estiver autorizada.

- **Administrador inicial:** defina `SITEBIO_ADMIN_MATRICULA` no `.env`. Essa matrícula é sempre autorizada e protegida (não pode ser removida pelo painel nem ter a conta excluída pela interface; só mudando o `.env`).
- **Outros administradores:** qualquer administrador pode adicionar ou remover matrículas no painel (*Administradores autorizados*). A nova matrícula passa a entrar como administrador no próximo login pelo SUAP.
- **Remover uma matrícula** revoga o acesso na hora e exclui a conta de administrador correspondente. Ninguém pode remover a própria matrícula.
- Se a matrícula de um administrador sair da lista enquanto ele está logado, a sessão é encerrada na próxima requisição.

## Editor de texto visual e imagens no meio do texto

- O administrador escreve direto na caixa de texto, sem código: Enter cria um novo parágrafo. Nas páginas fixas há botões de negrito, itálico, lista e link; as partes (título + texto) podem ser movidas ou inseridas logo abaixo de outra.
- Para colocar uma imagem **no meio do texto**: clique no lugar desejado e use **Inserir imagem**, escolhendo a miniatura. A imagem aparece de verdade na caixa de edição; para tirá-la, clique no ×. Imagens não colocadas no texto aparecem **centralizadas** no final.
- Por baixo dos panos, a figura é gravada como `[imagem N]` (N = posição da imagem na lista), então o site público e o banco continuam iguais. Ao remover uma imagem, ela some do texto e as seguintes são renumeradas automaticamente.
- O envio e a remoção de imagens acontecem sem recarregar a página, então o texto digitado não se perde (código em `static/js/editor-visual.js`).
- Cada imagem tem no máximo 5 MB e deve ser PNG, JPG, GIF ou WEBP.

## Feedbacks publicáveis

Ao enviar um feedback ou comentário, o usuário pode marcar *Permito que o SiteBio publique esta mensagem*. Só nesse caso o administrador vê o botão **Publicar no site**; a mensagem aparece em *O que a comunidade diz* (página de modalidades) com apenas o primeiro nome do autor. Se o autor editar o texto ou retirar a autorização, a mensagem sai do ar até ser aprovada de novo.

## Plano de estudos

O estudante escolhe o **tempo por dia** (30 min a 3 h) e a **hora de início**; o plano mostra o horário de cada etapa, o total de cada dia e da semana. Dias com tema de dúvida (*Reforço*) ganham +15 min, e o domingo inclui quiz extra desses temas e até 3 conteúdos publicados recentes.