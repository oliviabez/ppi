from werkzeug.security import generate_password_hash, check_password_hash
from app import db
from app.constantes import PERFIL_ESTUDANTE, PERFIL_PUBLICO, PERFIL_ADMIN
from app.models.usuario import Usuario
from app.services.MatriculaService import MatriculaService
from app.services.AuthService import SuapAuthError


class UsuarioService:
    """Cadastro, autenticação, edição e exclusão de usuários no MySQL."""

    @staticmethod
    def gerar_hash(texto):
        return generate_password_hash(texto)

    @staticmethod
    def cadastrar_de_verificacao(reg):
        """Cria a conta a partir do registro de verificação (e-mail já confirmado)."""
        novo = Usuario(nome=reg.nome.strip(), email=reg.email, perfil=PERFIL_PUBLICO, senha=reg.senha_hash)
        db.session.add(novo)
        db.session.commit()
        return novo

    @classmethod
    def validar_cadastro(cls, email):
        """Regras do cadastro (público externo) que o formulário não cobre. Devolve {campo: mensagem}."""
        erros = {}
        if cls.buscar_por_email(email):
            erros['email'] = "Já existe uma conta com este e-mail."
        return erros

    @staticmethod
    def buscar_por_id(usuario_id):
        return db.session.get(Usuario, usuario_id)

    @staticmethod
    def buscar_por_email(email):
        return Usuario.query.filter_by(email=(email or "").strip().lower()).first()

    @classmethod
    def autenticar(cls, email, senha):
        """Login por e-mail e senha: só Público externo. Contas do SUAP (sem senha) e de
        administrador não entram por aqui (administrador entra somente pelo SUAP)."""
        usuario = cls.buscar_por_email(email)
        if (usuario is None or not usuario.senha or usuario.matricula
                or usuario.perfil == PERFIL_ADMIN):
            return None
        return usuario if check_password_hash(usuario.senha, senha) else None

    @classmethod
    def atualizar(cls, usuario_id, dados):
        usuario = cls.buscar_por_id(usuario_id)
        if usuario is None:
            return None
        usuario.nome = dados["nome"].strip()
        usuario.email = dados["email"].strip().lower()
        if dados.get("senha"):
            usuario.senha = generate_password_hash(dados["senha"])
        db.session.commit()
        return usuario

    @classmethod
    def entrar_via_suap(cls, dados_suap):
        """Cria ou atualiza a conta a partir dos dados do SUAP e devolve o Usuario.
        - Perfil: matrícula autorizada -> Admin; senão, vínculo 'Aluno' -> Estudante; senão, nega.
        - Nome e e-mail são sobrescritos pelos do SUAP a cada entrada."""
        matricula = MatriculaService.normalizar(dados_suap.get("matricula_suap"))
        if not matricula:
            raise SuapAuthError("O SUAP não informou a matrícula. Contate o suporte.")
        if MatriculaService.esta_autorizada(matricula):
            perfil = PERFIL_ADMIN
        elif dados_suap["tipo_vinculo"] == "Aluno":
            perfil = PERFIL_ESTUDANTE
        else:
            raise SuapAuthError(
                "Seu vínculo no SUAP não tem acesso ao SiteBio. Só estudantes e administradores "
                "autorizados entram pelo SUAP; o público externo usa e-mail e senha.")

        email = dados_suap["email"]
        usuario = Usuario.query.filter_by(matricula=matricula).first()
        outro = cls.buscar_por_email(email)
        if usuario is None and outro is not None:
            if outro.matricula and outro.matricula != matricula:
                raise SuapAuthError("Este e-mail já está vinculado a outra matrícula. Contate o suporte.")
            usuario = outro                          # conta antiga com o mesmo e-mail (confirmado)
        elif usuario is not None and outro is not None and outro.id != usuario.id:
            raise SuapAuthError("O e-mail do SUAP já está em uso por outra conta. Contate o suporte.")

        if usuario is None:
            usuario = Usuario()
            db.session.add(usuario)
        usuario.nome = dados_suap["nome"].strip()[:100]
        usuario.email = email[:120]
        usuario.matricula = matricula
        usuario.perfil = perfil
        usuario.senha = None                         # senha nunca fica guardada em conta do SUAP
        db.session.commit()
        return usuario

    @classmethod
    def excluir(cls, usuario_id):
        usuario = cls.buscar_por_id(usuario_id)
        if usuario is None:
            return False
        db.session.delete(usuario)
        db.session.commit()
        return True

    @staticmethod
    def listar_todos():
        return Usuario.query.order_by(Usuario.id).all()

    @classmethod
    def contar_por_perfil(cls):
        contagem = {PERFIL_ESTUDANTE: 0, PERFIL_PUBLICO: 0, PERFIL_ADMIN: 0}
        for usuario in cls.listar_todos():
            contagem[usuario.perfil] = contagem.get(usuario.perfil, 0) + 1
        return contagem