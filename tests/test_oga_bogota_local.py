import pandas as pd
import pytest
from siams.oga_bogota import cargar_revision, vista_habilitada


@pytest.mark.parametrize('territorio,opcion,direccion,esperado', [
    ('Bogotá','1','127.0.0.1',True), ('Bogotá','1','::1',True),
    ('Bogotá',None,'127.0.0.1',False), ('Bogotá','1',None,False),
    ('Bogotá','1','0.0.0.0',False), ('Leticia','1','127.0.0.1',False),
])
def test_gate(territorio, opcion, direccion, esperado):
    assert vista_habilitada(territorio, opcion, direccion) == esperado


def paquete(tmp_path):
    pd.DataFrame([dict(id='A', tipo='P', estado='ACTIVO', profundidad_reportada_m='10', unidad_captada='')]).to_csv(tmp_path/'inventario_puntos.csv',index=False)
    datos = [ ('A','2020-01-01','3',''), ('A','2020-01-02','4','SIN_COTA_MEDICION'),
              ('A','2020-01-03','5',''), ('A','2020-01-03','6',''),
              ('A','2020-01-04','7','SECO_O_NO_MONITOREADO'), ('A','mal','2',''),
              ('X','2020-01-05','8',''), ('A','2020-01-06','inf',''),
              ('A','2020-01-07','-1',''), ('A','2020-01-08','seco','') ]
    pd.DataFrame([dict(fila_excel=i+2,id=a,fecha_original_iso=b,profundidad_original=c,metodo='',alertas=d) for i,(a,b,c,d) in enumerate(datos)]).to_csv(tmp_path/'niveles_revision.csv',index=False)


def test_revision_sin_borrar_filas(tmp_path):
    paquete(tmp_path)
    inv,niv=cargar_revision(tmp_path)
    assert len(inv)==1 and len(niv)==10
    assert niv.graficable.tolist()==[True,True,False,False,False,False,False,False,True,False]
    assert niv.loc[1,'alertas']=='SIN_COTA_MEDICION'


def test_inventario_duplicado(tmp_path):
    paquete(tmp_path)
    p=tmp_path/'inventario_puntos.csv'
    d=pd.read_csv(p); pd.concat([d,d]).to_csv(p,index=False)
    with pytest.raises(ValueError): cargar_revision(tmp_path)


def test_paquete_ausente(tmp_path):
    with pytest.raises(OSError): cargar_revision(tmp_path)
