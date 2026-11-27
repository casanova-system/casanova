"""Etiqueta Vidro — gera etiquetas para cada vidro cadastrado na OP.

Uma OP pode ter N vidros. Cada vidro tem uma dimensão (largura x altura)
e uma quantidade; a etiqueta é gerada por vidro, repetida `quantidade` vezes.
"""
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, get_object_or_404
from django.utils import timezone

from core.models import ObraOP, ObraOPVidro
from core.views.permissao import requer_rotina


@login_required(login_url='login')
@requer_rotina('etiqueta_vidro')
def etiqueta_vidro(request):
    """Lista os vidros cadastrados nas OPs para escolher a etiqueta."""
    cliente = (request.GET.get('cliente') or '').strip()
    esquadria = (request.GET.get('esquadria') or '').strip()
    vidros = ObraOPVidro.objects.select_related('op', 'op__obra').order_by('-op_id', 'posicao')
    clientes = sorted(set(
        ObraOP.objects.exclude(cliente='').exclude(cliente__isnull=True)
        .values_list('cliente', flat=True)
    ))
    esquadrias = sorted(set(
        ObraOP.objects.exclude(codigo_esquadria='').values_list('codigo_esquadria', flat=True)
    ))
    if cliente:
        vidros = vidros.filter(op__cliente__iexact=cliente)
    if esquadria:
        vidros = vidros.filter(op__codigo_esquadria__iexact=esquadria)

    # Agrupa os vidros por OP, mantendo a ordem de chegada
    grupos = {}
    for v in vidros:
        grupos.setdefault(v.op_id, {'op': v.op, 'vidros': []})['vidros'].append(v)
    grupos = list(grupos.values())

    return render(request, 'core/industria/etiqueta_vidro_lista.html', {
        'grupos': grupos,
        'total_vidros': len(vidros),
        'clientes': clientes,
        'cliente': cliente,
        'esquadrias': esquadrias,
        'esquadria': esquadria,
    })


@login_required(login_url='login')
@requer_rotina('etiqueta_vidro')
def etiqueta_vidro_op(request, vidro_id):
    """Etiqueta de um vidro específico (repetida conforme a quantidade)."""
    vidro = get_object_or_404(ObraOPVidro, pk=vidro_id)
    op = vidro.op
    peso = float(op.peso or 0)
    # formata como 9,999 (ponto milhar + virgula decimal)
    peso_str = f'{peso:,.3f}'.replace(',', '_').replace('.', ',').replace('_', '.')
    return render(request, 'core/industria/etiqueta_vidro.html', {
        'op': op,
        'vidro': vidro,
        'data_atual': timezone.localdate().strftime('%d/%m/%Y'),
        'peso_op': peso_str,
        'quantidade_range': range(max(1, vidro.quantidade or 1)),
    })
