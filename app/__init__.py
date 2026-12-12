import os
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from config import Config

app = Flask(__name__)
app.config.from_object(Config)
app.config["PASTA_UPLOADS"] = os.path.join(app.root_path, "static", "uploads")

try:
    os.makedirs(app.config["PASTA_UPLOADS"], exist_ok=True)
except OSError:
    pass

# Conversor de URL "tema": o tema 'Célula' (com acento) vira 'celula' no endereço.
# Caminhos com acento dão 404 na Vercel; no banco e no código o nome continua 'Célula'.
from werkzeug.routing import BaseConverter, ValidationError  # noqa: E402
from app.constantes import TEMAS_CONTEUDO  # noqa: E402


def _slug(texto):
    import unicodedata
    return unicodedata.normalize('NFKD', texto).encode('ascii', 'ignore').decode().lower()


class TemaConverter(BaseConverter):
    regex = r'[^/]+'

    def to_python(self, valor):
        for tema, _ in TEMAS_CONTEUDO:
            if valor == tema or _slug(valor) == _slug(tema):
                return tema
        raise ValidationError()          # tema inexistente -> 404

    def to_url(self, valor):
        return _slug(str(valor))


app.url_map.converters['tema'] = TemaConverter

db = SQLAlchemy(app)
migrate = Migrate(app, db)  # registra o comando "flask db ..."

from app import models  # noqa: E402,F401
from app import hooks, template_filters  # noqa: E402,F401
from app.routes import BLUEPRINTS  # noqa: E402

for blueprint in BLUEPRINTS:
    app.register_blueprint(blueprint)

