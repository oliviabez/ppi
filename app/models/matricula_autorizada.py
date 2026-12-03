from datetime import datetime
from app import db


class MatriculaAutorizada(db.Model):
    """Matrículas do SUAP que entram como Administrador. Qualquer administrador
    adiciona ou remove daqui (painel admin). A matrícula inicial (.env) não fica
    nesta tabela: ela é sempre autorizada e protegida (ver MatriculaService)."""
    __tablename__ = 'matriculas_autorizadas'

    id = db.Column(db.Integer, primary_key=True)
    matricula = db.Column(db.String(30), unique=True, nullable=False)
    data = db.Column(db.DateTime, default=datetime.now)

    def __repr__(self):
        return f'<MatriculaAutorizada {self.matricula}>'