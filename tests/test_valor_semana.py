"""Valor de segunda a sexta (fora feriado) separado do de fim de semana e feriado (v1.34)."""
from conftest import passo, js, rodar

ACR = "S.locais.find(l=>/Acrízio/.test(l.nome)).id"
SB = "S.locais.find(l=>/São Benedito/.test(l.nome)).id"


def test_migracao_poe_valor_de_semana_nas_duas_upas(abrir):
    pg = abrir()
    por = {l['nome']: l for l in js(pg, "S.locais")}
    acr, sb = por['UPA Acrízio Menezes (Justinópolis)'], por['UPA São Benedito']
    assert (acr['vDia'], acr['vNoite'], acr['vDiaSem'], acr['vNoiteSem']) == (1350, 1350, 1300, 1300)
    assert (sb['vDia'], sb['vNoite'], sb['vDiaSem'], sb['vNoiteSem']) == (1600, 1600, 1450, 1450)
    assert not por['Hospital São Judas'].get('vDiaSem'), 'outros locais não mudam'
    assert not por['PA Hospital Madalena'].get('vDiaSem')


def test_feriados_nacionais(abrir):
    pg = abrir()
    sim = ['2026-12-25', '2027-01-01', '2026-04-03', '2027-03-26', '2026-11-20', '2027-04-21', '2026-11-02']
    nao = ['2026-12-14', '2027-02-08', '2027-05-27', '2026-12-24']
    assert all(js(pg, f"ehFeriado('{d}')") for d in sim)
    assert not any(js(pg, f"ehFeriado('{d}')") for d in nao), 'Carnaval e Corpus Christi não entram'
    assert js(pg, "diaDeSemana('2026-12-11')") and not js(pg, "diaDeSemana('2026-12-12')")
    assert not js(pg, "diaDeSemana('2026-12-25')"), 'feriado numa sexta conta como fim de semana'


def abrir_form(pg, data, local):
    rodar(pg, f"openSheet(null,'{data}','remunerado')"); passo(pg)
    pg.select_option('#f-local', js(pg, local)); passo(pg, 100)


def valor(pg):
    return float(pg.input_value('#f-valor') or 0)


def test_formulario_usa_valor_do_dia(abrir):
    pg = abrir()
    abrir_form(pg, '2026-12-14', ACR)                     # segunda
    pg.click('#f-turno .chip[data-v="diurno"]'); pg.click('#f-dur .chip[data-v="12"]'); passo(pg, 100)
    assert valor(pg) == 1300
    assert 'segunda a sexta' in pg.inner_text('#janela')
    pg.click('#f-turno .chip[data-v="noturno"]'); passo(pg, 100)
    assert valor(pg) == 1300
    pg.fill('#f-date', '2026-12-12'); pg.dispatch_event('#f-date', 'change'); passo(pg, 100)   # sábado
    assert valor(pg) == 1350 and 'fim de semana e feriado' in pg.inner_text('#janela')
    pg.fill('#f-date', '2026-12-25'); pg.dispatch_event('#f-date', 'change'); passo(pg, 100)   # Natal, sexta
    assert valor(pg) == 1350
    pg.select_option('#f-local', js(pg, SB)); passo(pg, 100)
    assert valor(pg) == 1600
    pg.fill('#f-date', '2026-12-16'); pg.dispatch_event('#f-date', 'change'); passo(pg, 100)   # quarta
    assert valor(pg) == 1450
    pg.click('#f-dur .chip[data-v="24"]'); passo(pg, 100)
    assert valor(pg) == 2900


def test_valor_digitado_nao_muda_com_a_data(abrir):
    pg = abrir()
    abrir_form(pg, '2026-12-14', SB)
    pg.fill('#f-valor', '1500'); pg.dispatch_event('#f-valor', 'input')
    pg.fill('#f-date', '2026-12-12'); pg.dispatch_event('#f-date', 'change'); passo(pg, 100)
    assert valor(pg) == 1500


def test_folha_rapida_usa_valor_do_dia(abrir):
    pg = abrir()
    acr = js(pg, ACR)
    rodar(pg, "abrirNovoRapido('2026-12-14')"); passo(pg, 400)
    pg.click(f'#sheet-novo [data-qloc="{acr}"]'); pg.click('#sheet-novo [data-qtn="diurno"]'); passo(pg, 100)
    p = js(pg, "plantaoDaFolha()")
    assert (p['valor'], p['liquido']) == (1300, 1300)
    assert js(pg, "plantaoDaFolha('h24').valor") == 2600
    rodar(pg, "_qs.data = '2026-12-13'; pintarNovoRapido()"); passo(pg, 100)            # domingo
    assert js(pg, "plantaoDaFolha().valor") == 1350
    pg.click('#qs-go'); passo(pg, 400)
    assert js(pg, "S.shifts[S.shifts.length-1].valor") == 1350


def test_de_sempre_recalcula_para_o_dia(abrir):
    pg = abrir()
    sb = js(pg, SB)
    rodar(pg, f"""
      const add = (id,data) => S.shifts.push({{id,categoria:'remunerado',data,hora:'07:00',duracao:12,turno:'diurno',localId:'{sb}',
        valor:1600,liquido:1600,pago:false,pagoEm:'',venc:'',tipo:'meu',colega:'',contra:'',quitado:false,obs:''}});
      for(let i=0;i<9;i++) add('M'+i, '2026-09-'+String(5+i*2).padStart(2,'0'));
      S.shifts = S.shifts.filter(s => !(s.localId !== '{sb}' && s.data >= '2026-05-01'));
      await store.save(S); render();""")
    passo(pg, 300)
    i = js(pg, f"modelosFrequentes(3).findIndex(m => m.localId === '{sb}' && m.hora === '07:00' && +m.duracao === 12)")
    assert i >= 0
    rodar(pg, "abrirNovoRapido('2026-10-21')"); passo(pg, 400)                        # quarta
    assert js(pg, "brl(1450)") in pg.inner_text(f'#sheet-novo [data-qmod="{i}"]')
    pg.click(f'#sheet-novo [data-qmod="{i}"]'); passo(pg, 400)
    if js(pg, "!!(_qs && _qs.confirmar)"):
        pg.click('#qs-go'); passo(pg, 400)
    novo = js(pg, "S.shifts[S.shifts.length-1]")
    assert (novo['data'], novo['valor'], novo['liquido']) == ('2026-10-21', 1450, 1450)


def test_repeticao_cada_data_com_seu_valor(abrir):
    pg = abrir()
    abrir_form(pg, '2026-12-11', SB)                      # sexta
    pg.click('#f-turno .chip[data-v="diurno"]'); pg.click('#f-dur .chip[data-v="12"]'); passo(pg, 100)
    pg.select_option('#f-rep', 'sem'); pg.fill('#f-rep-ate', '2026-12-26'); pg.dispatch_event('#f-rep-ate', 'input')
    rodar(pg, "conflitoOk = true"); pg.click('#sh-save'); passo(pg, 500)
    sb = js(pg, SB)
    novos = {s['data']: s['valor'] for s in js(pg, f"S.shifts.filter(s => s.localId === '{sb}' && s.data >= '2026-12-11')")}
    assert novos == {'2026-12-11': 1450, '2026-12-18': 1450, '2026-12-25': 1600}, novos


def test_plantao_salvo_nao_muda_ao_editar(abrir):
    pg = abrir()
    sb = js(pg, SB)
    rodar(pg, f"""S.shifts.push({{id:'Z1',categoria:'remunerado',data:'2026-12-16',hora:'07:00',duracao:12,turno:'diurno',localId:'{sb}',
        valor:1600,liquido:1600,pago:false,pagoEm:'',venc:'',tipo:'meu',colega:'',contra:'',quitado:false,obs:''}}); await store.save(S);""")
    rodar(pg, "openSheet(S.shifts.find(s=>s.id==='Z1'))"); passo(pg)
    assert valor(pg) == 1600
    pg.fill('#f-date', '2026-12-17'); pg.dispatch_event('#f-date', 'change'); passo(pg, 100)
    assert valor(pg) == 1600, 'valor já lançado é do usuário'


def test_local_mostra_e_salva_valores_de_semana(abrir):
    pg = abrir()
    pg.click('nav button[data-v="locais"]'); passo(pg, 400)
    assert 'seg a sex' in pg.inner_text('#loc-list') and 'fim de semana e feriado' in pg.inner_text('#loc-list')
    rodar(pg, f"openLocal(getLocal({SB}))"); passo(pg)
    assert pg.input_value('#l-dia-sem') == '1450' and pg.input_value('#l-dia') == '1600'
    pg.fill('#l-noite-sem', '1500'); pg.click('#l-save'); passo(pg, 400)
    assert js(pg, f"getLocal({SB}).vNoiteSem") == 1500 and js(pg, f"getLocal({SB}).vDiaSem") == 1450
