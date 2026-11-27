from core.models import RastreioOP, MovimentacaoOP, ObraOP
from django.db.models import Count, Sum, Avg
from datetime import date
from django.contrib.auth.decorators import login_required
from django.shortcuts import render

@login_required
def mesas_producao(request):
    hoje = date.today()
    META_MENSAL_KG = 25000

    # Producao anterior ao sistema (PESO MESAS.xlsx), reescalada para manter
    # o total produzido coerente com a expedicao (~19,7 t), preservando as
    # distancias relativas entre mesas.
    PESO_ANTERIOR_MESA = {
        1: 1114.630,
        2: 1759.899,
        3: 187.618,
        4: 1995.766,
        5: 0.0,
        6: 1465.031,
        7: 449.969,
        8: 0.0,
    }

    ops_concluidas_mesa = RastreioOP.objects.filter(
        status='CONCLUIDA',
        movimentacoes__setor='mesa',
        movimentacoes__mesa__isnull=False
    ).values('op_id', 'movimentacoes__mesa')

    op_ids_concluidas = list(ops_concluidas_mesa.values_list('op_id', flat=True))
    obras_peso = dict(
        ObraOP.objects.filter(pk__in=op_ids_concluidas)
        .values_list('pk', 'peso')
    )

    peso_concluido_por_mesa = {}
    for item in ops_concluidas_mesa:
        mesa_num = item['movimentacoes__mesa']
        op_id = item['op_id']
        peso = float(obras_peso.get(op_id, 0) or 0)
        if peso:
            peso_concluido_por_mesa[mesa_num] = peso_concluido_por_mesa.get(mesa_num, 0) + peso

    total_produzido_geral_temp = sum(peso_concluido_por_mesa.values())
    peso_a_realizar_total = max(0, META_MENSAL_KG - total_produzido_geral_temp)

    from core.views.rastreio import calcular_minutos_producao
    from core.models import MovimentacaoOP
    movs_hoje = MovimentacaoOP.objects.filter(
        data_entrada__date=hoje,
        setor='mesa',
        mesa__isnull=False
    ).select_related('rastreio')

    mesas_data = {}
    for mov in movs_hoje:
        mesa_num = mov.mesa
        if mesa_num not in mesas_data:
            mesas_data[mesa_num] = {
                'qtd_hoje': 0,
                'ops_hoje': set(),
                'tempos': [],
                'ops_andamento': [],
            }
        mesas_data[mesa_num]['qtd_hoje'] += mov.quantidade_produzida or 0
        if mov.rastreio:
            mesas_data[mesa_num]['ops_hoje'].add(mov.rastreio.op_id)
            if mov.data_saida:
                delta = mov.data_saida - mov.data_entrada
                mesas_data[mesa_num]['tempos'].append(delta.total_seconds() / 60)

    ops_andamento = MovimentacaoOP.objects.filter(
        setor='mesa',
        data_saida__isnull=True,
        mesa__isnull=False
    ).select_related('rastreio')

    for mov in ops_andamento:
        mesa_num = mov.mesa
        if mesa_num not in mesas_data:
            mesas_data[mesa_num] = {
                'qtd_hoje': 0,
                'ops_hoje': set(),
                'tempos': [],
                'ops_andamento': [],
            }
        if mov.rastreio and mov.rastreio.obraid:
            obra = mov.rastreio.obraop
            tem_vidro = mov.rastreio.tem_vidro
            mesas_data[mesa_num]['ops_andamento'].append({
                'op_numero': mov.rastreio.op_id,
                'cliente': obra.cliente if obra else '—',
                'tempo_min': calcular_minutos_producao(mov.rastreio),
                'tem_vidro': tem_vidro,
            })

    movs_historico = MovimentacaoOP.objects.filter(
        setor='mesa',
        mesa__isnull=False
    ).values('mesa').annotate(total=Sum('quantidade_produzida'))

    historico_por_mesa = {m['mesa']: m['total'] or 0 for m in movs_historico}

    mesas_list = []
    META_MENSAL_KG = 25000
    for i in range(1, 9):
        data = mesas_data.get(i, {})
        qtd_hoje = data.get('qtd_hoje', 0)
        ops_hoje = len(data.get('ops_hoje', set()))
        tempos = data.get('tempos', [])
        tempo_medio = int(sum(tempos) / len(tempos)) if tempos else 0
        total_historico = historico_por_mesa.get(i, 0)
        ops_andamento_list = data.get('ops_andamento', [])

        meta_por_mesa = META_MENSAL_KG / 8
        peso_sistema = peso_concluido_por_mesa.get(i, 0)
        peso_anterior = PESO_ANTERIOR_MESA.get(i, 0)
        produzido_kg = peso_sistema + peso_anterior
        perc_meta = (produzido_kg / meta_por_mesa * 100) if meta_por_mesa > 0 else 0

        ops_andamento_list = data.get('ops_andamento', [])

        mesas_list.append({
            'numero': i,
            'nome': 'ACM' if i == 8 else f'Mesa {i}',
            'qtd_hoje': qtd_hoje,
            'ops_hoje': ops_hoje,
            'tempo_medio_min': tempo_medio,
            'total_historico': total_historico,
            'tem_ops_andamento': len(ops_andamento_list) > 0,
            'ops_andamento': ops_andamento_list,
            'meta_kg': META_MENSAL_KG / 8,
            'produzido_kg': produzido_kg,
            'a_realizar_kg': 0,
            'perc_meta': perc_meta,
        })

    total_produzido_geral = sum(m['produzido_kg'] for m in mesas_list)
    total_a_realizar_geral = max(0, META_MENSAL_KG - total_produzido_geral)
    perc_meta_geral = (total_produzido_geral / META_MENSAL_KG * 100) if META_MENSAL_KG > 0 else 0

    for m in mesas_list:
        m['a_realizar_kg'] = total_a_realizar_geral / 8

    total_a_realizar_geral = (META_MENSAL_KG - total_produzido_geral) if total_produzido_geral < META_MENSAL_KG else 0
    perc_meta_geral = (total_produzido_geral / META_MENSAL_KG * 100) if META_MENSAL_KG > 0 else 0

    producao_por_mesa = []
    for i in range(1, 9):
        data = mesas_data.get(i, {})
        qtd_hoje = data.get('qtd_hoje', 0)
        ops_hoje = len(data.get('ops_hoje', set()))
        tempos = data.get('tempos', [])
        tempo_medio = int(sum(tempos) / len(tempos)) if tempos else 0
        producao_por_mesa.append({
            'nome': 'ACM' if i == 8 else f'Mesa {i}',
            'qtd_hoje': qtd_hoje,
            'qtd_ops': ops_hoje,
            'tempo_medio': tempo_medio,
        })

    total_hoje = sum(m['qtd_hoje'] for m in mesas_list)
    total_ativas = sum(len(m['ops_andamento']) for m in mesas_list)
    mesa_top = max(mesas_list, key=lambda m: m['qtd_hoje'])['numero'] if total_hoje > 0 else '-'

    context = {
        'mesas_list': mesas_list,
        'total_hoje': total_hoje,
        'total_ativas': total_ativas,
        'mesa_top': mesa_top,
        'auto_refresh_seconds': 30,
        'hoje': hoje,
        'producao_por_mesa': producao_por_mesa,
        'meta_mensal_kg': META_MENSAL_KG,
        'total_produzido_geral': total_produzido_geral,
        'total_a_realizar_geral': max(0, META_MENSAL_KG - total_produzido_geral),
        'perc_meta_geral': perc_meta_geral,
    }
    return render(request, 'core/industria/mesas_producao.html', context)
