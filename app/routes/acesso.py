"""Login, cadastro (com confirmação do e-mail), sair e recuperação de senha."""
from secrets import token_urlsafe
from flask import Blueprint, render_template, request, flash, redirect, url_for, session, g
from app.forms import UsuarioForm, LoginForm, EsqueciSenhaForm, ConfirmarCadastroForm, RedefinirSenhaForm
from app.services import (UsuarioService, EmailService, VerificacaoService, AuthService, SuapAuthError,
                          mensagens_email)
from app.utils import exigir_csrf, pagina_inicial
from app.constantes import PERFIL_ADMIN

bp = Blueprint('acesso', __name__)


def _iniciar_sessao(usuario):
    """Abre a sessão do usuário. permanent=True ativa a expiração por inatividade
    (SITEBIO_SESSAO_MINUTOS): a cada requisição o prazo recomeça."""
    session.clear()                      # evita reaproveitar sessão antiga
    session['usuario_id'] = usuario.id
    session.permanent = True


@bp.route('/')
def index():
    # Quem não está logado já foi mandado para /auth pelo carregar_usuario().
    if g.usuario:
        return redirect(pagina_inicial(g.usuario))
    else:
        return redirect(url_for('acesso.auth'))
    
def _tipo_de_acesso_confere(usuario, login_form):
    """Confere se a conta combina com a opção marcada na tela de login.
    - 'Administrador': a conta precisa ser admin E o código de administrador precisa estar certo.
    - 'Público externo': a conta NÃO pode ser admin (admin entra marcando a opção de administrador).
    O código só é conferido para admin; público externo nunca precisa dele."""
    eh_admin = usuario.perfil == PERFIL_ADMIN
    if login_form.tipo_acesso.data == PERFIL_ADMIN:
        return eh_admin and UsuarioService.codigo_admin_correto(login_form.codigo_admin.data)
    return not eh_admin   


@bp.route('/auth', methods=['GET', 'POST'])
def auth():
    """Tela de login. O cadastro fica em outra tela (/cadastro), acessada por um link."""
    if g.usuario:
        return redirect(pagina_inicial(g.usuario))

    login_form = LoginForm(prefix='login')

    if request.method == 'POST' and login_form.submit.data:
        if login_form.validate_on_submit():
            # Público externo e Administrador entram por aqui; Estudante entra pelo SUAP.
            usuario = UsuarioService.autenticar(login_form.email.data, login_form.senha.data)
            if usuario and _tipo_de_acesso_confere(usuario, login_form):
                _iniciar_sessao(usuario)
                flash(f"Bem-vindo(a), {usuario.nome.split()[0]}!", "success")
                return redirect(pagina_inicial(usuario))
            # Mensagem única de propósito: não revela se foi o e-mail, a senha ou o código que errou.
            flash("E-mail, senha, tipo de acesso ou código de administrador incorretos. Estudantes entram pelo SUAP.", "danger")
        else:
            flash("Erro ao realizar login. Preencha os campos corretamente.", "danger")

    return render_template('auth/auth.html', login_form=login_form, PERFIL_ADMIN=PERFIL_ADMIN)

@bp.route('/login/suap')
def login_suap():
    """Estudante: manda a pessoa para o SUAP (OAuth2)."""
    if g.usuario:
        return redirect(pagina_inicial(g.usuario))
    state = token_urlsafe(32)
    redirect_uri = url_for('acesso.login_suap_callback', _external=True)
    session['suap_oauth_state'] = state
    try:
        url = AuthService.get_authorization_url(redirect_uri, state)
    except RuntimeError:
        flash("O login com o SUAP ainda não foi configurado. Defina SUAP_CLIENT_ID e "
              "SUAP_CLIENT_SECRET no arquivo .env.", "warning")
        return redirect(url_for('acesso.auth'))
    return redirect(url)


@bp.route('/login/suap/callback')
def login_suap_callback():
    """Retorno do SUAP: valida o state, troca o código pelos dados e cria/atualiza a conta."""
    state = session.pop('suap_oauth_state', None)
    if state is None or state != request.args.get('state'):
        flash("Sessão de login com o SUAP inválida ou expirada. Tente novamente.", "danger")
        return redirect(url_for('acesso.auth'))
    if request.args.get('error'):
        flash("Login com o SUAP cancelado.", "warning")
        return redirect(url_for('acesso.auth'))
    code = request.args.get('code')
    if not code:
        flash("O SUAP não enviou o código de autorização. Tente novamente.", "danger")
        return redirect(url_for('acesso.auth'))
    try:
        dados_suap = AuthService.get_user_data(code, url_for('acesso.login_suap_callback', _external=True))
        usuario = UsuarioService.entrar_via_suap(dados_suap)
    except SuapAuthError as erro:
        flash(str(erro), "danger")
        return redirect(url_for('acesso.auth'))
    _iniciar_sessao(usuario)
    flash(f"Bem-vindo(a), {usuario.nome.split()[0]}!", "success")
    return redirect(pagina_inicial(usuario))


def _enviar_codigo_de_cadastro(form):
    """Guarda os dados do cadastro e manda o código ao e-mail. Devolve o e-mail se enviou, senão None."""
    email = form.email.data.strip().lower()
    espera = VerificacaoService.segundos_para_reenviar('cadastro', email)
    if espera:
        flash(f"Já enviamos um código para este e-mail. Aguarde {espera} s para pedir outro.", "info")
        return None
    codigo = VerificacaoService.gerar(
        'cadastro', email, nome=form.nome.data.strip(), perfil=form.perfil.data,
        senha_hash=UsuarioService.gerar_hash(form.senha.data))
    if not EmailService.enviar(email, 'SiteBio — confirme seu e-mail',
                               mensagens_email.codigo_verificacao(form.nome.data, codigo, 'confirmar seu cadastro')):
        VerificacaoService.cancelar('cadastro', email)
        flash("Não foi possível enviar o e-mail de confirmação. Confira o endereço e tente de novo.", "danger")
        return None
    return email


@bp.route('/cadastro', methods=['GET', 'POST'])
def cadastro():
    """Passo 1: dados do cadastro. O código enviado ao e-mail (passo 2) confirma que o e-mail existe."""
    if g.usuario:
        return redirect(pagina_inicial(g.usuario))

    usuario_form = UsuarioForm(prefix='cad')

    if request.method == 'POST' and usuario_form.submit.data:
        if usuario_form.validate_on_submit():
            erros = UsuarioService.validar_cadastro(usuario_form.email.data, usuario_form.perfil.data,
                                                    usuario_form.codigo_admin.data)
            for campo, mensagem in erros.items():
                campo_form = getattr(usuario_form, campo)
                campo_form.errors = list(campo_form.errors) + [mensagem]
            if not erros:
                email = _enviar_codigo_de_cadastro(usuario_form)
                if email:
                    flash(f"Enviamos um código de 6 números para {email} (vale 15 minutos). "
                          "Digite-o abaixo para criar a conta. Olhe também a caixa de spam.", "info")
                    return redirect(url_for('acesso.confirmar_cadastro', email=email))
                return render_template('auth/cadastro.html', usuario_form=usuario_form)
        flash("Erro ao cadastrar. Verifique os dados inseridos.", "danger")

    return render_template('auth/cadastro.html', usuario_form=usuario_form)


@bp.route('/cadastro/confirmar', methods=['GET', 'POST'])
def confirmar_cadastro():
    """Passo 2: o código recebido por e-mail. Só aqui a conta é criada."""
    if g.usuario:
        return redirect(pagina_inicial(g.usuario))
    form = ConfirmarCadastroForm(prefix='conf')
    if request.method == 'GET':
        form.email.data = request.args.get('email', '')
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        reg, erro = VerificacaoService.validar('cadastro', email, form.codigo.data)
        if erro:
            form.codigo.errors = list(form.codigo.errors) + [erro]
        elif UsuarioService.buscar_por_email(email):
            VerificacaoService.consumir(reg)
            form.email.errors = list(form.email.errors) + ["Já existe uma conta com este e-mail."]
        else:
            usuario = UsuarioService.cadastrar_de_verificacao(reg)
            VerificacaoService.consumir(reg)
            enviado = EmailService.enviar(
                email, 'Bem-vindo(a) ao SiteBio!',
                mensagens_email.boas_vindas_cadastro(usuario.nome, usuario.perfil,
                                                     url_for('acesso.auth', _external=True)))
            flash("E-mail confirmado e conta criada com sucesso! Agora é só entrar."
                  + ("" if enviado else " (Não foi possível enviar o e-mail de boas-vindas.)"), "success")
            return redirect(url_for('acesso.auth'))
    return render_template('auth/confirmar_cadastro.html', form=form)


@bp.route('/sair', methods=['POST'])
def sair():
    exigir_csrf()
    session.clear()
    flash("Você saiu da sua conta.", "info")
    return redirect(url_for('acesso.auth'))


@bp.route('/esqueci-senha', methods=['GET', 'POST'])
def esqueci_senha():
    if g.usuario:
        return redirect(pagina_inicial(g.usuario))
    form = EsqueciSenhaForm(prefix='esq')
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        usuario = UsuarioService.buscar_por_email(email)
        if usuario and VerificacaoService.segundos_para_reenviar('senha', email) == 0:
            codigo = VerificacaoService.gerar('senha', email)
            EmailService.enviar(email, 'SiteBio — código para criar uma nova senha',
                                mensagens_email.codigo_verificacao(usuario.nome, codigo, 'redefinir sua senha'))
        # Mensagem igual exista a conta ou não: não revela quais e-mails estão cadastrados.
        flash("Se este e-mail estiver cadastrado, enviamos um código de 6 números (vale 15 minutos). "
              "Olhe também a caixa de spam.", "info")
        return redirect(url_for('acesso.redefinir_senha', email=email))
    return render_template('auth/esqueci_senha.html', form=form)


@bp.route('/redefinir-senha', methods=['GET', 'POST'])
def redefinir_senha():
    if g.usuario:
        return redirect(pagina_inicial(g.usuario))
    form = RedefinirSenhaForm(prefix='red')
    if request.method == 'GET':
        form.email.data = request.args.get('email', '')
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        reg, erro = VerificacaoService.validar('senha', email, form.codigo.data)
        usuario = UsuarioService.buscar_por_email(email)
        if erro:
            form.codigo.errors = list(form.codigo.errors) + [erro]
        elif usuario is None:
            form.email.errors = list(form.email.errors) + ["E-mail não encontrado."]
        else:
            UsuarioService.atualizar(usuario.id, {'nome': usuario.nome, 'email': usuario.email,
                                                  'senha': form.senha.data})
            VerificacaoService.consumir(reg)
            flash("Senha alterada com sucesso! Entre com a nova senha.", "success")
            return redirect(url_for('acesso.auth'))
    return render_template('auth/redefinir_senha.html', form=form)