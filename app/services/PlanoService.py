"""Plano de estudos semanal (só estudantes), com horários.

segunda a sexta, um conteúdo fixo por dia (igual para todos). Não há sábado nem domingo.
Os temas em que o aluno mais errou aparecem com a etiqueta "Reforço".

Cada dia tem 2 passos: o estudo (ocupa o tempo do dia, menos o fechamento) e o fechamento (refazer o quiz).
Como cada dia tem um bloco só, não existe divisão de tempo entre blocos: o cálculo é só uma subtração.
"""
import re

OPCOES_MINUTOS = (30, 45, 60, 90, 120, 180)    # tempo disponível por dia
MINUTOS_PADRAO = 60
INICIO_PADRAO = '19:00'
FECHAMENTO_DIA = 10            # refazer o quiz do dia
MAX_TEMAS_ENFASE = 2           # temas com mais erros que ganham a etiqueta "Reforço"

_HORA = re.compile(r'^([01]\d|2[0-3]):([0-5]\d)$')

# (título do bloco, tema, endpoint da página fixa)
BLOCOS = {
    'celula': ('Célula e Microscópio', 'Célula', 'conteudo.celula'),
    'teoria': ('Teoria Celular e Organelas', 'Célula', 'conteudo.celula'),
    'citologia': ('Citologia', 'Citologia', 'conteudo.citologia'),
    'dna': ('DNA e Cromossomos', 'DNA', 'conteudo.dna'),
    'engrenagem': ('A Engrenagem da Vida', 'Metabolismo', 'conteudo.cont'),
}

# Modelo da semana (igual para todos os estudantes): um conteúdo por dia
SEMANA = [
    ('Segunda', 'celula'),
    ('Terça', 'teoria'),
    ('Quarta', 'citologia'),
    ('Quinta', 'dna'),
    ('Sexta', 'engrenagem'),
]


def _hora(minutos_do_dia):
    """Converte minutos desde a meia-noite em 'HH:MM' (ex.: 1140 -> '19:00')."""
    return f"{(minutos_do_dia // 60) % 24:02d}:{minutos_do_dia % 60:02d}"


class PlanoService:
    OPCOES_MINUTOS = OPCOES_MINUTOS

    @staticmethod
    def validar_parametros(minutos, inicio):
        """Aceita só valores conhecidos (o que vem da URL não é confiável)."""
        try:
            minutos = int(minutos)
        except (TypeError, ValueError):
            minutos = MINUTOS_PADRAO
        if minutos not in OPCOES_MINUTOS:
            minutos = MINUTOS_PADRAO
        if not _HORA.match(inicio or ''):
            inicio = INICIO_PADRAO
        return minutos, inicio

    @staticmethod
    def montar(duvidas, minutos_dia=MINUTOS_PADRAO, inicio=INICIO_PADRAO):
        """duvidas = saída de RespostaQuizService.duvidas_por_tema() (do tema com mais erros para o menor).
        Devolve (dias, temas_enfase). Cada dia: {'dia', 'passos', 'total'}; cada passo tem 'tipo'
        ('estudo' | 'fechamento'), 'inicio', 'fim' e 'minutos'."""
        # Os 2 temas com mais erros (a lista já vem ordenada): os blocos desses temas ganham "Reforço"
        enfase = [d['tema'] for d in duvidas if d['erros'] > 0][:MAX_TEMAS_ENFASE]
        h, m = (int(x) for x in inicio.split(':'))

        dias = []
        for nome_dia, chave in SEMANA:
            titulo, tema, rota = BLOCOS[chave]
            estudo = minutos_dia - FECHAMENTO_DIA          # tempo de estudo = tempo do dia - fechamento
            comeco = h * 60 + m                            # hora de início, em minutos
            fim_estudo = comeco + estudo
            passos = [
                dict(tipo='estudo', titulo=titulo, tema=tema, rota=rota, conteudo_id=None,
                     reforco=tema in enfase, minutos=estudo,
                     inicio=_hora(comeco), fim=_hora(fim_estudo)),
                dict(tipo='fechamento', temas=[tema], minutos=FECHAMENTO_DIA,
                     inicio=_hora(fim_estudo), fim=_hora(fim_estudo + FECHAMENTO_DIA)),
            ]
            dias.append(dict(dia=nome_dia, passos=passos, total=sum(p['minutos'] for p in passos)))
        return dias, enfase
    
"""Plano de estudos semanal (só estudantes), com horários.

Versão simples: segunda a sexta, um conteúdo fixo por dia (igual para todos). Não há sábado nem domingo.
Os temas em que o aluno mais errou aparecem com a etiqueta "Reforço".

Cada dia tem 2 passos: o estudo (ocupa o tempo do dia, menos o fechamento) e o fechamento (refazer o quiz).
Como cada dia tem um bloco só, não existe divisão de tempo entre blocos: o cálculo é só uma subtração.
"""
import re

OPCOES_MINUTOS = (30, 45, 60, 90, 120, 180)    # tempo disponível por dia
MINUTOS_PADRAO = 60
INICIO_PADRAO = '19:00'
FECHAMENTO_DIA = 10            # refazer o quiz do dia
MAX_TEMAS_ENFASE = 2           # temas com mais erros que ganham a etiqueta "Reforço"

_HORA = re.compile(r'^([01]\d|2[0-3]):([0-5]\d)$')

# (título do bloco, tema, endpoint da página fixa)
BLOCOS = {
    'celula': ('Célula e Microscópio', 'Célula', 'conteudo.celula'),
    'teoria': ('Teoria Celular e Organelas', 'Célula', 'conteudo.celula'),
    'citologia': ('Citologia', 'Citologia', 'conteudo.citologia'),
    'dna': ('DNA e Cromossomos', 'DNA', 'conteudo.dna'),
    'engrenagem': ('A Engrenagem da Vida', 'Metabolismo', 'conteudo.cont'),
}

# Modelo da semana (igual para todos os estudantes): um conteúdo por dia
SEMANA = [
    ('Segunda', 'celula'),
    ('Terça', 'teoria'),
    ('Quarta', 'citologia'),
    ('Quinta', 'dna'),
    ('Sexta', 'engrenagem'),
]


def _hora(minutos_do_dia):
    """Converte minutos desde a meia-noite em 'HH:MM' (ex.: 1140 -> '19:00')."""
    return f"{(minutos_do_dia // 60) % 24:02d}:{minutos_do_dia % 60:02d}"


class PlanoService:
    OPCOES_MINUTOS = OPCOES_MINUTOS

    @staticmethod
    def validar_parametros(minutos, inicio):
        """Aceita só valores conhecidos (o que vem da URL não é confiável)."""
        try:
            minutos = int(minutos)
        except (TypeError, ValueError):
            minutos = MINUTOS_PADRAO
        if minutos not in OPCOES_MINUTOS:
            minutos = MINUTOS_PADRAO
        if not _HORA.match(inicio or ''):
            inicio = INICIO_PADRAO
        return minutos, inicio

    @staticmethod
    def montar(duvidas, minutos_dia=MINUTOS_PADRAO, inicio=INICIO_PADRAO):
        """duvidas = saída de RespostaQuizService.duvidas_por_tema() (do tema com mais erros para o menor).
        Devolve (dias, temas_enfase). Cada dia: {'dia', 'passos', 'total'}; cada passo tem 'tipo'
        ('estudo' | 'fechamento'), 'inicio', 'fim' e 'minutos'."""
        # Os 2 temas com mais erros (a lista já vem ordenada): os blocos desses temas ganham "Reforço"
        enfase = [d['tema'] for d in duvidas if d['erros'] > 0][:MAX_TEMAS_ENFASE]
        h, m = (int(x) for x in inicio.split(':'))

        dias = []
        for nome_dia, chave in SEMANA:
            titulo, tema, rota = BLOCOS[chave]
            estudo = minutos_dia - FECHAMENTO_DIA          # tempo de estudo = tempo do dia - fechamento
            comeco = h * 60 + m                            # hora de início, em minutos
            fim_estudo = comeco + estudo
            passos = [
                dict(tipo='estudo', titulo=titulo, tema=tema, rota=rota, conteudo_id=None,
                     reforco=tema in enfase, minutos=estudo,
                     inicio=_hora(comeco), fim=_hora(fim_estudo)),
                dict(tipo='fechamento', temas=[tema], minutos=FECHAMENTO_DIA,
                     inicio=_hora(fim_estudo), fim=_hora(fim_estudo + FECHAMENTO_DIA)),
            ]
            dias.append(dict(dia=nome_dia, passos=passos, total=sum(p['minutos'] for p in passos)))
        return dias, enfase