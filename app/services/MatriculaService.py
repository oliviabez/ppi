"""Lista de matrículas autorizadas a entrar como Administrador pelo SUAP."""
import re
from flask import current_app
from app import db
from app.constantes import PERFIL_ADMIN
from app.models.matricula_autorizada import MatriculaAutorizada
from app.models.usuario import Usuario

PADRAO_MATRICULA = re.compile(r'^[A-Za-z0-9]{3,30}$')


class MatriculaService:
    @staticmethod
    def normalizar(matricula):
        return (matricula or '').strip()

    @staticmethod
    def inicial():
        """Matrícula do administrador inicial (SITEBIO_ADMIN_MATRICULA no .env). '' se não definida."""
        return (current_app.config.get('ADMIN_MATRICULA_INICIAL') or '').strip()

    @classmethod
    def eh_protegida(cls, matricula):
        inicial = cls.inicial()
        return bool(inicial) and cls.normalizar(matricula) == inicial

    @classmethod
    def esta_autorizada(cls, matricula):
        """True se a matrícula é a inicial (.env) ou está na lista do banco."""
        matricula = cls.normalizar(matricula)
        if not matricula:
            return False
        if cls.eh_protegida(matricula):
            return True
        return MatriculaAutorizada.query.filter_by(matricula=matricula).first() is not None

    @classmethod
    def admin_continua_autorizado(cls, usuario):
        return usuario.perfil == PERFIL_ADMIN and cls.esta_autorizada(usuario.matricula)

    @classmethod
    def listar(cls):
        """Lista para o painel: [{'id', 'matricula', 'protegida', 'nome'}]. A inicial vem primeiro."""
        itens = []
        inicial = cls.inicial()
        if inicial:
            itens.append({'id': None, 'matricula': inicial, 'protegida': True})
        for m in MatriculaAutorizada.query.order_by(MatriculaAutorizada.id).all():
            if m.matricula != inicial:
                itens.append({'id': m.id, 'matricula': m.matricula, 'protegida': False})
        contas = {u.matricula: u for u in Usuario.query.filter(
            Usuario.matricula.in_([i['matricula'] for i in itens] or [''])).all()}
        for item in itens:
            conta = contas.get(item['matricula'])
            item['nome'] = conta.nome if conta else None
        return itens

    @classmethod
    def adicionar(cls, matricula):
        """Devolve (True, None) ou (False, mensagem de erro)."""
        matricula = cls.normalizar(matricula)
        if not PADRAO_MATRICULA.match(matricula):
            return False, "Informe uma matrícula válida (3 a 30 letras ou números, sem espaços)."
        if cls.esta_autorizada(matricula):
            return False, "Esta matrícula já está na lista de autorizados."
        db.session.add(MatriculaAutorizada(matricula=matricula))
        db.session.commit()
        return True, None

    @classmethod
    def remover(cls, matricula_id, matricula_do_admin_logado):
        """Tira a matrícula da lista e revoga na hora o acesso: se já existe uma conta de
        administrador com essa matrícula, ela é excluída (senão voltaria como admin no próximo
        login). Devolve (True, None) ou (False, mensagem de erro)."""
        item = db.session.get(MatriculaAutorizada, matricula_id)
        if item is None:
            return False, "Matrícula não encontrada."
        if cls.eh_protegida(item.matricula):
            return False, "A matrícula do administrador inicial só pode ser alterada pelo arquivo .env."
        if item.matricula == cls.normalizar(matricula_do_admin_logado):
            return False, "Você não pode remover a sua própria matrícula da lista."
        conta = Usuario.query.filter_by(matricula=item.matricula, perfil=PERFIL_ADMIN).first()
        if conta is not None:
            db.session.delete(conta)
        db.session.delete(item)
        db.session.commit()
        return True, None

    @classmethod
    def remover_por_matricula(cls, matricula):
        """Usado quando o próprio administrador exclui a conta: a matrícula sai da lista."""
        MatriculaAutorizada.query.filter_by(matricula=cls.normalizar(matricula)).delete()
        db.session.commit()