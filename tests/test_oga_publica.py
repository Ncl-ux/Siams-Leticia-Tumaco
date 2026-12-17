import json
from unittest.mock import Mock
import pytest
from siams import oga_navegacion as nav, oga_publica as pub

@pytest.mark.parametrize('seccion,vista',[(k,v) for k,vs in nav.VISTAS.items() for v in vs if v in pub.VISTAS_PUBLICAS])
def test_publico_solo_derivados(monkeypatch,seccion,vista):
    monkeypatch.delenv('SIAMS_OGA_LOCAL',raising=False)
    monkeypatch.setattr(pub,'disponible',lambda:True)
    m=Mock(return_value=True);monkeypatch.setattr(pub,'mostrar',m)
    st=Mock();st.get_option.return_value='0.0.0.0'
    assert nav.mostrar_vista(st,'Bogotá',seccion,vista)
    m.assert_called_once_with(st,vista)
    assert not nav.mostrar_vista(st,'Bogotá',nav.MODELO,None)
    assert not nav.mostrar_vista(st,'Leticia',seccion,vista)


def test_producto_no_valido(tmp_path):
    p=tmp_path/'resumen.json';p.write_text(json.dumps({'version':1}),encoding='utf8')
    with pytest.raises(ValueError): pub.leer(p)


def test_producto_versionado_si_existe():
    if not pub.disponible(): pytest.skip('Producto generado explícitamente en la instalación con datos locales.')
    d=pub.leer();texto=json.dumps(d,ensure_ascii=False)
    for campo in ('fila_excel','ruta_original','profundidad_original','d18O_original','d2H_original','valor_original','resistividad_original','"muestra":','"informe":','"archivo":','"fecha_grafica":'):
        assert campo not in texto
    assert d['piezometria']['monitoreados']>0
    assert len(d['geofisica'])>0

@pytest.mark.parametrize('vista,consulta,diagrama',[
    ('Monitoreo del campus',c,None) for c in ('Serie mensual','Fluctuaciones','Respuesta a la lluvia','Coherencia')
]+[('Estaciones del campus',None,None)]+[
    ('Laboratorio OGA',c,None) for c in ('Conductividad','Facies y balance','Composición iónica')
]+[('Laboratorio OGA','Diagramas',v) for v in ('Piper','Stiff','Gibbs')]+[
    ('Campañas OGA',c,None) for c in ('Firmas isotópicas','Exceso de deuterio','Comparación')
]+[('Ensayos OGA',c,None) for c in ('Pérdidas del pozo','Recuperación y transmisividad')]+[
    ('Geotecnia y geofísica del campus',c,None) for c in ('Ajuste eléctrico','Sensibilidad y calidad')
]+[('Consumo del campus',c,None) for c in ('Facturación EAAB','Medidores internos','Aprovechamiento')])
def test_render_producto_real_si_existe(monkeypatch,vista,consulta,diagrama):
    if not pub.disponible(): pytest.skip('Producto local aún no generado')
    from contextlib import nullcontext
    st=Mock()
    st.columns.side_effect=lambda n: [st]*n
    st.expander.side_effect=lambda *a,**k: nullcontext()
    st.selectbox.side_effect=lambda label,options,index=0,**k: options[index]
    st.radio.side_effect=lambda label,options,**k: options[0]
    st.number_input.side_effect=lambda label,**k: k['value']
    monkeypatch.setattr(pub,'selector',lambda st,etiqueta,opciones,**kwargs:(diagrama if etiqueta=='Diagrama' else consulta) or opciones[0])
    assert pub.mostrar(st,vista)
    st.caption.assert_called()
    st.download_button.assert_not_called()
