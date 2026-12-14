# SiteBio

Site de Biologia do IFRN feito com Flask. Tem conteúdos, quizzes, plano de estudos e área de administração.

## Perfis

- **Estudante:** entra pelo SUAP.
- **Público externo:** cadastro com e-mail e senha.
- **Administrador:** cadastro com e-mail, senha e o código definido no `.env`.

## Como rodar

Requisitos: Python 3.10+.

```bash
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env           # Windows: copy .env.example .env
python -m flask --app run.py db upgrade
python run.py
```

Abra http://127.0.0.1:5000.

## Configuração

No `.env`, o mínimo para começar:

```text
CURRENT_DATABASE=sqlite
SITEBIO_SECRET_KEY=uma-chave-aleatoria
SITEBIO_ADMIN_CODIGO=um-codigo-secreto
```

`CURRENT_DATABASE` pode ser `sqlite`, `mysql` (padrão) ou `postgresql` (produção). Os demais campos estão explicados no `.env.example`.

Para criar o primeiro administrador, acesse `/cadastro` e escolha o perfil Administrador.

## Publicação

Na Vercel, use `requirements.producao.txt`, `CURRENT_DATABASE=postgresql` (Supabase) e as mesmas variáveis do `.env`.

Atenção: as imagens enviadas ficam em `app/static/uploads/`, que não é permanente na Vercel.