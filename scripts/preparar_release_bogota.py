"""Prepara una rama pública SIN subirla ni mezclar el historial OGA privado."""
import argparse
import subprocess
from pathlib import Path
import sys

RAIZ=Path(__file__).resolve().parents[1]
RAMA='publicacion-bogota-v1'
BASE='origin/refactor-siams-v1'


def git(cwd,*args):
    return subprocess.check_output(['git',*args],cwd=cwd,text=True,encoding='utf-8').strip()


def run(cwd,*args):
    subprocess.run(['git',*args],cwd=cwd,check=True)


def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('--destino',type=Path,default=RAIZ.parent/'SIAMS-Bogota-PUBLICO');args=a.parse_args();dest=args.destino.resolve()
    if git(RAIZ,'branch','--show-current')!='refactor-siams-v1': raise SystemExit('Ejecutar en refactor-siams-v1.')
    if git(RAIZ,'status','--porcelain'): raise SystemExit('Guardar los cambios explícitos antes de preparar el release.')
    if dest.exists() or git(RAIZ,'branch','--list',RAMA): raise SystemExit('Destino o rama de publicación ya existe; no se sobrescribe.')
    resumen='data/processed/oga_publica_bogota/resumen.json'
    if not git(RAIZ,'ls-files',resumen): raise SystemExit('Falta versionar el producto estadístico público.')
    if len(git(RAIZ,'ls-files','data/processed/cartografia_bogota/').splitlines())!=16: raise SystemExit('Faltan capas cartográficas o metadatos.')
    run(RAIZ,'fetch','origin','refactor-siams-v1')
    run(RAIZ,'merge-base','--is-ancestor',BASE,'HEAD')
    # El punto de partida remoto debe ser anterior a la integración privada.
    if git(RAIZ,'ls-tree','-r','--name-only',BASE,'siams/oga_modelo_conceptual.py','privado/'):
        raise SystemExit('La base remota incluye material interno; revisar historial antes de publicar.')
    run(RAIZ,'worktree','add','-b',RAMA,str(dest),BASE)
    run(dest,'merge','--squash','refactor-siams-v1')
    # Excluir la propuesta, sus tests internos y las notas locales de OGA. Su método público se describe en BOGOTA_OGA_PUBLICA.md.
    for name in ['siams/oga_modelo_conceptual.py','tests/test_oga_modelo_conceptual.py']:
        run(dest,'rm','-f','--',name)
    for p in (dest/'docs').glob('OGA_*.md'):
        run(dest,'rm','-f','--',p.relative_to(dest).as_posix())
    # Adaptar los documentos generales sin publicar las referencias a notas internas retiradas.
    for p in (dest/'docs').glob('SIAMS_1_0*.md'):
        text=p.read_text(encoding='utf-8-sig')
        if p.name=='SIAMS_1_0_OPERACION.md':
            idx=text.find('## 6. OGA: operación privada')
            if idx>=0: text=text[:idx]+'''## 6. OGA: publicación de resultados derivados\n\nLa versión pública utiliza exclusivamente `data/processed/oga_publica_bogota/resumen.json`. No contiene las bases originales ni la propuesta de investigación interna. Ver [productos públicos](BOGOTA_OGA_PUBLICA.md). La atribución a OGA es obligatoria.\n'''
            text=text.replace('Uso local, finalidad autorizada y citación obligatoria.','Resultados estadísticos derivados, finalidad académica y citación obligatoria.')
        elif p.name=='SIAMS_1_0_METODOLOGIA.md':
            text='\n'.join(line for line in text.splitlines() if not line.startswith('| A07 propuesta |'))+'\n'
            text=text.replace(' y `oga_modelo_conceptual.py`','').replace('Las notas de trabajo A01–A07 incluyen resultados institucionales; conservarlas según la política de acceso y revisar antes de cualquier publicación.','Ver [productos públicos](BOGOTA_OGA_PUBLICA.md). Las bases y notas internas no forman parte de esta distribución.')
        else:
            # En los documentos generales, eliminar líneas con enlaces a las notas internas retiradas.
            text='\n'.join(line for line in text.splitlines() if not ('OGA_' in line and '.md' in line))+'\n'
        p.write_text(text,encoding='utf-8');run(dest,'add','--',p.relative_to(dest).as_posix())
    archivos=git(dest,'ls-files').splitlines()
    prohibidos=[p for p in archivos if p.startswith(('privado/','_auditoria_siams/','data/raw/')) or p.endswith(('secrets.toml','.netrc','oga_modelo_conceptual.py','OGA_A07_MODELO_CONCEPTUAL.md'))]
    # Mantener insumos históricos ya publicados en la base remota, pero no agregar privados nuevos.
    existentes=set(git(RAIZ,'ls-tree','-r','--name-only',BASE).splitlines());prohibidos=[p for p in prohibidos if p not in existentes]
    if prohibidos: raise SystemExit('Archivos no admitidos en el release: '+str(prohibidos))
    candidatos=[p for p in archivos if 'oga_publica_bogota/' in p]
    if candidatos!=[resumen]: raise SystemExit('Productos públicos no previstos: '+str(candidatos))
    run(dest,'diff','--cached','--check')
    print('\nRama preparada sin commit ni push:',dest,flush=True)
    print('Revisar git diff --cached --stat y ejecutar la suite en ese directorio.',flush=True)

if __name__=='__main__':main()
