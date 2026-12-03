"""Meu cadastro: Público externo edita/exclui; contas do SUAP só consultam e podem excluir."""
from flask import Blueprint, render_template, flash, redirect, url_for, session, g
from app.constantes import PERFIL_ADMIN
from app.forms import PerfilForm, ExcluirContaForm
from app.services import UsuarioService, MatriculaService
from app.utils import exigir_csrf

bp = Blueprint('perfil', __name__)


@bp.route('/perfil', methods=['GET', 'POST'])
def perfil():
    if g.usuario.eh_suap:
        # Nome e e-mail vêm do SUAP (atualizados a cada login): nada para editar aqui.
        return render_template('shared/perfil.html', form=None, excluir_form=None,
                               protegida=MatriculaService.eh_protegida(g.usuario.matricula))
    form = PerfilForm(obj=g.usuario)
    if form.validate_on_submit():
        outro = UsuarioService.buscar_por_email(form.email.data)
        if outro is not None and outro.id != g.usuario.id:
            form.email.errors = list(form.email.errors) + ["Este e-mail já está em uso por outra conta."]
        elif not UsuarioService.autenticar(g.usuario.email, form.senha_atual.data):
            form.senha_atual.errors = list(form.senha_atual.errors) + ["Senha atual incorreta."]
        else:
            UsuarioService.atualizar(g.usuario.id, {'nome': form.nome.data, 'email': form.email.data,
                                                    'senha': form.senha_nova.data})
            flash("Cadastro atualizado com sucesso.", "success")
            return redirect(url_for('perfil.perfil'))
    return render_template('shared/perfil.html', form=form, excluir_form=ExcluirContaForm(prefix='excluir'),
                           protegida=False)


@bp.route('/perfil/excluir', methods=['POST'])
def perfil_excluir():
    if g.usuario.eh_suap:
        exigir_csrf()                                   # conta do SUAP não tem senha: confirma pelo botão
        if MatriculaService.eh_protegida(g.usuario.matricula):
            flash("A conta do administrador inicial só pode ser alterada pelo arquivo .env ou pelo banco.", "danger")
            return redirect(url_for('perfil.perfil'))
        matricula, era_admin = g.usuario.matricula, g.usuario.perfil == PERFIL_ADMIN
        UsuarioService.excluir(g.usuario.id)
        if era_admin:                                   # senão voltaria como admin no próximo login
            MatriculaService.remover_por_matricula(matricula)
    else:
        form = ExcluirContaForm(prefix='excluir')
        if not form.validate_on_submit():
            flash("Digite sua senha para excluir a conta.", "danger")
            return redirect(url_for('perfil.perfil'))
        if not UsuarioService.autenticar(g.usuario.email, form.senha_atual.data):
            flash("Senha incorreta. A conta não foi excluída.", "danger")
            return redirect(url_for('perfil.perfil'))
        UsuarioService.excluir(g.usuario.id)
    session.clear()
    flash("Sua conta foi excluída.", "info")
    return redirect(url_for('acesso.auth'))