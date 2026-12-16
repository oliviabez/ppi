"""Imagens de conteúdos publicados e de páginas fixas (upload do administrador)."""
import os
import uuid
import urllib.error
import urllib.request
from flask import current_app
from app.constantes import EXTENSOES_IMAGEM
from app.models.imagem_conteudo import ImagemConteudo
from app.services.DBRepository import DBRepository

TAMANHO_MAX = 5 * 1024 * 1024      # 5 MB por imagem

_repo = DBRepository(ImagemConteudo)

_MIME_POR_EXT = {
    'png': 'image/png',
    'jpg': 'image/jpeg',
    'gif': 'image/gif',
    'webp': 'image/webp',
}

#Como a Vercel não guarda arquivos, as imagens vão para o Supabase Storage. O servidor envia o arquivo por 
# API usando uma chave secreta guardada em variável de ambiente,
#e no banco salvamos só o nome do arquivo. Para exibir, o site monta o link público do bucket

# No upload, o arquivo vai para o Supabase e o banco guarda só o nome.
#  Na hora de mostrar, o site junta o endereço
#  do projeto, o nome da pasta e o nome do arquivo para formar o link. 
# O navegador baixa a imagem direto do Supabase.


def _tipo_real(cabecalho):
    """Descobre o tipo pelos primeiros bytes (não confia só na extensão do nome)."""
    if cabecalho.startswith(b'\x89PNG\r\n\x1a\n'):
        return 'png'
    if cabecalho.startswith(b'\xff\xd8\xff'):
        return 'jpg'
    if cabecalho[:6] in (b'GIF87a', b'GIF89a'):
        return 'gif'
    if cabecalho[:4] == b'RIFF' and cabecalho[8:12] == b'WEBP':
        return 'webp'
    return None


def _config_supabase():
    url = (os.environ.get('SUPABASE_URL') or current_app.config.get('SUPABASE_URL') or '').rstrip('/')
    chave = os.environ.get('SUPABASE_SERVICE_ROLE_KEY') or current_app.config.get('SUPABASE_SERVICE_ROLE_KEY') or ''
    balde = os.environ.get('SUPABASE_BUCKET') or current_app.config.get('SUPABASE_BUCKET') or 'uploads'
    return url, chave, balde


def _enviar_storage(dados, caminho_objeto, tipo_ext):
    url, chave, balde = _config_supabase()
    if not url or not chave:
        raise RuntimeError("Variáveis SUPABASE_URL ou SUPABASE_SERVICE_ROLE_KEY não configuradas.")

    endpoint = f"{url}/storage/v1/object/{balde}/{caminho_objeto}"
    req = urllib.request.Request(
        endpoint,
        data=dados,
        method='POST',
        headers={
            'Authorization': f'Bearer {chave}',
            'apikey': chave,
            'Content-Type': _MIME_POR_EXT.get(tipo_ext, 'application/octet-stream'),
            'x-upsert': 'true',
        },
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        if resp.status not in (200, 201):
            raise RuntimeError(f"Falha no upload para o Supabase (HTTP {resp.status}).")


def _apagar_storage(caminho_objeto):
    url, chave, balde = _config_supabase()
    if not url or not chave or not caminho_objeto or caminho_objeto.startswith(('http://', 'https://')):
        return
    endpoint = f"{url}/storage/v1/object/{balde}/{caminho_objeto}"
    req = urllib.request.Request(
        endpoint,
        method='DELETE',
        headers={
            'Authorization': f'Bearer {chave}',
            'apikey': chave,
        },
    )
    try:
        urllib.request.urlopen(req, timeout=15)
    except urllib.error.HTTPError:
        pass


class ImagemService:
    @staticmethod
    def listar_conteudo(conteudo_id):
        return _repo.listar(conteudo_id=conteudo_id)

    @staticmethod
    def listar_pagina(pagina):
        return _repo.listar(pagina=pagina)

    @staticmethod
    def buscar(imagem_id):
        return _repo.buscar(imagem_id)

    @staticmethod
    def salvar_uploads(arquivos, legenda='', conteudo_id=None, pagina=None):
        """Valida e envia as imagens ao storage. Devolve (quantas_salvas, [mensagens de erro])."""
        salvas, erros = 0, []
        for arq in arquivos:
            if not arq or not arq.filename:
                continue
            nome = arq.filename
            ext = nome.rsplit('.', 1)[-1].lower() if '.' in nome else ''
            if ext not in EXTENSOES_IMAGEM:
                erros.append(f"'{nome}': formato não aceito (use PNG, JPG, GIF ou WEBP).")
                continue

            dados = arq.read(TAMANHO_MAX + 1)
            if len(dados) > TAMANHO_MAX:
                erros.append(f"'{nome}': maior que 5 MB.")
                continue

            tipo = _tipo_real(dados[:16])
            if tipo is None:
                erros.append(f"'{nome}': o arquivo não é uma imagem válida.")
                continue

            final = f"{uuid.uuid4().hex}.{tipo}"
            try:
                _enviar_storage(dados, final, tipo)
            except Exception as exc:
                erros.append(f"'{nome}': erro ao enviar para o armazenamento ({exc}).")
                continue

            _repo.adicionar(
                conteudo_id=conteudo_id,
                pagina=pagina,
                arquivo=final,
                legenda=(legenda or '').strip()[:200] or None,
            )
            salvas += 1
        return salvas, erros

    @staticmethod
    def excluir(imagem):
        nome_arquivo = imagem.arquivo
        _apagar_storage(nome_arquivo)
        _repo.excluir(imagem)

    @classmethod
    def excluir_do_conteudo(cls, conteudo_id):
        """Apaga os arquivos e os registros das imagens de um conteúdo que foi excluído."""
        for img in cls.listar_conteudo(conteudo_id):
            cls.excluir(img)