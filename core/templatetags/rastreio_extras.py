from django import template

register = template.Library()


@register.filter
def tempo_no_setor(rastreio, codigo_setor):
    """Retorna o tempo formatado que a OP ficou em um setor específico."""
    if not rastreio:
        return '—'
    return rastreio.tempo_no_setor_formatado(codigo_setor)


@register.filter
def status_tempo_setor_classe(rastreio, codigo_setor):
    """Retorna a classe CSS de status de tempo de um setor."""
    if not rastreio:
        return ''
    return rastreio.status_tempo_setor_classe(codigo_setor)


@register.filter
def status_tempo_setor_texto(rastreio, codigo_setor):
    """Retorna o texto de status de tempo de um setor."""
    if not rastreio:
        return ''
    status = rastreio.status_tempo_setor(codigo_setor)
    if status == 'CRITICO':
        return 'Crítico'
    if status == 'ATENCAO':
        return 'Atenção'
    return 'OK'


@register.filter
def get_mesa_mesa(movimentacoes):
    """Retorna o número da mesa da movimentação da mesa."""
    if not movimentacoes:
        return ''
    try:
        mov = movimentacoes.filter(setor='mesa', mesa__isnull=False).first()
        return mov.mesa if mov else ''
    except Exception:
        return ''


@register.filter
def dict_get(d, key):
    """Retorna o valor de um dict pela chave."""
    if not d:
        return None
    return d.get(key)


@register.filter
def get_qtd_hoje(mesa_data):
    """Retorna qtd_hoje do dict da mesa."""
    if not mesa_data:
        return 0
    return mesa_data.get('qtd_hoje', 0)


@register.filter
def get_ops_hoje(mesa_data):
    """Retorna ops_hoje do dict da mesa."""
    if not mesa_data:
        return 0
    return mesa_data.get('ops_hoje', 0)


@register.filter
def get_tempo_medio_min(mesa_data):
    """Retorna tempo_medio_min do dict da mesa."""
    if not mesa_data:
        return 0
    return mesa_data.get('tempo_medio_min', 0)


@register.filter
def get_total_historico(mesa_data):
    """Retorna total_historico do dict da mesa."""
    if not mesa_data:
        return 0
    return mesa_data.get('total_historico', 0)


@register.filter
def get_ops_andamento(mesa_data):
    """Retorna ops_andamento do dict da mesa."""
    if not mesa_data:
        return []
    return mesa_data.get('ops_andamento', [])


@register.filter
def dict_sum_qtd_hoje(mesas_data):
    """Soma qtd_hoje de todas as mesas."""
    if not mesas_data:
        return 0
    return sum(m.get('qtd_hoje', 0) for m in mesas_data.values())


@register.filter
def dict_sum_ops_andamento(mesas_data):
    """Soma ops em andamento de todas as mesas."""
    if not mesas_data:
        return 0
    return sum(len(m.get('ops_andamento', [])) for m in mesas_data.values())


@register.filter
def dict_max_mesa(mesas_data):
    """Retorna o número da mesa mais produtiva hoje."""
    if not mesas_data:
        return '-'
    max_mesa = max(mesas_data.items(), key=lambda x: x[1].get('qtd_hoje', 0))
    if max_mesa[1].get('qtd_hoje', 0) > 0:
        return str(max_mesa[0])
    return '-'


@register.filter
def minutos_formatado(minutos):
    """Formata minutos para formato legível (ex: '2h 30min', '45min')."""
    if minutos is None:
        return '—'
    try:
        m = int(minutos)
    except (ValueError, TypeError):
        return '—'
    if m < 60:
        return f'{m}min'
    horas = m // 60
    mins = m % 60
    return f'{horas}h {mins}min' if mins else f'{horas}h'
