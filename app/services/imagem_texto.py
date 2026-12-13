import os
import re
from flask import url_for
from markupsafe import Markup

TOKEN = re.compile(r'\[\s*imagem\s+(\d+)\s*\]', re.I)
_PARAGRAFO_SO_COM_TOKEN = re.compile(r'<p[^>]*>\s*\[\s*imagem\s+(\d+)\s*\]\s*</p>', re.I)
_BLOCOS = re.compile(r'\n\s*\n')


def url_imagem(arquivo):
    if not arquivo:
        return ''
    if arquivo.startswith('http://') or arquivo.startswith('https://'):
        return arquivo
    base_url = (os.environ.get('SUPABASE_URL') or '').rstrip('/')
    balde = os.environ.get('SUPABASE_BUCKET') or 'uploads'
    if base_url:
        return f"{base_url}/storage/v1/object/public/{balde}/{arquivo.lstrip('/')}"
    return url_for('static', filename='uploads/' + arquivo.lstrip('/'))


def marca(numero):
    """Mantida para compatibilidade com ao_remover."""
    return f'[imagem {numero}]'


def numeros_usados(textos):
    """Nenhuma imagem fica presa no meio do texto."""
    return set()


def ao_remover(texto, numero):
    """Limpa eventuais marcações antigas ao excluir uma imagem."""
    def troca(m):
        n = int(m.group(1))
        return '' if n == numero else (marca(n - 1) if n > numero else m.group(0))
    limpo = TOKEN.sub(troca, texto or '')
    return re.sub(r'<p[^>]*>\s*</p>', '', limpo)


def livres(imagens, textos):
    """Todas as imagens vão sempre para o final do bloco/conteúdo."""
    return list(imagens)


def sem_marcas(texto):
    """Texto sem as marcações [imagem N] (para prévias)."""
    return re.sub(r'\s{2,}', ' ', TOKEN.sub('', texto or '')).strip()


def figura(img):
    """HTML centralizado de uma imagem, com legenda opcional."""
    legenda = (Markup('<figcaption class="small mt-1"><em>%s</em></figcaption>') % img.legenda
               if img.legenda else '')
    return Markup('<figure class="figura-conteudo"><img class="img-fluid rounded" src="%s" alt="%s" '
                  'loading="lazy">%s</figure>') % (url_imagem(img.arquivo),
                                                    img.legenda or 'Imagem do conteúdo', legenda)


def figuras(imagens):
    return Markup('').join(figura(img) for img in imagens)


def _paragrafo(texto):
    return Markup('<p>%s</p>') % Markup('<br>\n').join(Markup.escape(linha) for linha in texto.split('\n'))


def texto_com_imagens(texto, imagens):
    """Renderiza apenas o texto em parágrafos (as imagens vão todas para o final)."""
    limpo = TOKEN.sub('', texto or '')
    saida = []
    for bloco in _BLOCOS.split(limpo):
        parte = bloco.strip()
        if parte:
            saida.append(_paragrafo(parte))
    return Markup('').join(saida)


def html_com_imagens(html, imagens):
    """Remove qualquer [imagem N] do meio do HTML (as imagens vão todas para o final)."""
    html = _PARAGRAFO_SO_COM_TOKEN.sub('', html or '')
    return Markup(TOKEN.sub('', html))


# ── Editor visual do administrador ──
def figura_editor(img):
    legenda = (Markup('<figcaption>%s</figcaption>') % img.legenda) if img.legenda else Markup('')
    return Markup('<figure class="figura-editor" contenteditable="false" data-img="%s">'
                  '<img src="%s" alt="%s" draggable="false">%s'
                  '<button type="button" class="figura-tirar" title="Tirar a imagem do texto">&times;</button>'
                  '</figure>') % (img.id, url_imagem(img.arquivo),
                                  img.legenda or 'Imagem', legenda)


def texto_para_editor(texto, imagens):
    saida = []
    for bloco in _BLOCOS.split(texto or ''):
        pos = 0
        for m in TOKEN.finditer(bloco):
            antes = bloco[pos:m.start()].strip()
            if antes:
                saida.append(_paragrafo(antes))
            n = int(m.group(1))
            if 1 <= n <= len(imagens):
                saida.append(figura_editor(imagens[n - 1]))
            pos = m.end()
        resto = bloco[pos:].strip()
        if resto:
            saida.append(_paragrafo(resto))
    return Markup('').join(saida) or Markup('<p><br></p>')


def html_para_editor(html, imagens):
    from app.services.sanitizar import limpar_html
    html = limpar_html(html)

    def troca(m):
        n = int(m.group(1))
        return str(figura_editor(imagens[n - 1])) if 1 <= n <= len(imagens) else ''
    html = _PARAGRAFO_SO_COM_TOKEN.sub(troca, html)
    return Markup(TOKEN.sub(troca, html) or '<p><br></p>')