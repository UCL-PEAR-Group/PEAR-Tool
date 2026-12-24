"""Rebuild only the three generated regions in the offline design viewer. No dependencies."""
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
TARGET = HERE.parent / 'PEAR_GUI_Review.html'

def read(name):
    return (HERE / name).read_text(encoding='utf-8')

def bundle(html):
    data = {key: json.loads(read(stem+'.json')) for key, stem in [
        ('jointBrief','joint_brief'),('fitSensitivity','fit_sensitivity'),('seals','seal_bands'),('interfaces','interfaces'),('specs','specifications'), ('sections','sections'), ('review','review'), ('plan','plan'), ('patterns','patterns'),
        ('acceptance','acceptance'), ('motion','motion'), ('dynamics','dynamics'), ('catalogue','catalogue'), ('hydraulics','hydraulics'), ('leads','leads')]}
    ids = ['M%02d' % n for n in range(1,13)]
    assert ids == [m['id'] for m in data['specs']] == list(data['sections'])
    assert ids == [m['id'] for m in data['motion']]
    assert ids == [m['id'] for m in data['dynamics']]
    assert all(m['basis'] and m['url'].startswith('https://') for m in data['dynamics'])
    assert all(1<=len(m['params'])<=3 and m['url'].startswith('https://') for m in data['motion'])
    assert ids == [m['id'] for m in data['interfaces']]
    assert len(data['seals']['rings'])==30 and len(data['seals']['cases'])==4
    assert [r['72.115']['passed'] for r in data['fitSensitivity']]==[False,True,True,True]
    hydraulic = data['hydraulics']
    assert ids == [m['id'] for m in hydraulic['mechanisms']]
    for a, b in zip(data['specs'], hydraulic['mechanisms']):
        assert a['name'] == b['name']
        assert all(b[key] for key in ('opening','loss','closure','reverse','next'))
        for r in b['records']:
            assert r['url'].startswith('https://') and r['source'] and r['conditions']
    assert [c['gate'] for c in data['acceptance']] == ['S04','S05','S05','S04','S05','S06','S03']
    products = data['catalogue']['products']
    observations = data['catalogue']['observations']
    assert all(p['mechanism'] in ids and p['url'].startswith('https://') for p in products)
    assert {o['product'] for o in observations} == {p['id'] for p in products}
    allowed = {p['id'] for p in products if not p['study'] and p['mechanism'] != 'M12'}
    assert all(o['product'] in allowed and o['url'].startswith('https://') for o in data['leads'])
    for m in data['specs']:
        assert all(1 <= t['source'] <= len(m['sources']) for t in m['facts'])
        assert all(s['url'].startswith('https://') for s in m['sources'])
        assert all(i is None or 1 <= i <= len(m['facts']) for i in m['index'])
    for key, n, prefix in [('gates',16,'S'),('criteria',10,'C')]:
        assert [int(g[0].removeprefix(prefix)) for g in data['review'][key]] == list(range(1,n+1))
    # Short lines keep diffs local to a profile and avoid executable data in script tags.
    raw = json.dumps(data,ensure_ascii=False,indent=1).replace('<',r'\u003c')
    js = '\n'.join(read(name+'.js') for name in ('duty','rules','means','hydraulics','acceptance','limits','opening','motion','dynamics','reversal','plots','reversal-panel',
        'pressure','fidelity','waveform','wave-panel','drive','drive-panel','radial','obstacles','fit','fit-panel','plate','pattern','clamp','fastener20','joint','clock','contact','sealmap','static19','torque21','land22','material23','plan22','joint-panel','seat-panel','section17','flex17','flex-panel','stack18','stack-panel','envelope24','combinations25','barrel26','capacity27','actuator28','screw29','disc29','motor29','motor-equations','motor-panel','case30','actuator-panel','capacity-panel','envelope-panel','panel'))
    assert '</script' not in js.lower()
    for start,end,inside in [
        ('/* BEGIN valve CSS */','/* END valve CSS */',read('panel.css')),
        ('<!-- BEGIN valve data -->','<!-- END valve data -->','<script type="application/json" id="valveData">'+raw+'</script>'),
        ('/* BEGIN valve code */','/* END valve code */',js)]:
        if html.count(start)!=1 or html.count(end)!=1:
            raise ValueError('Check the marker for '+start)
        html = html.split(start)[0]+start+'\n'+inside.rstrip()+'\n'+end+html.split(end)[1]
    return html

if __name__ == '__main__':
    old = TARGET.read_text(encoding='utf-8')
    result = bundle(old)
    if '--check' in sys.argv:
        if result != old:
            raise SystemExit('Viewer out of date. Run python valves/build.py')
        print('Viewer matches the valve sources.')
    else:
        TARGET.write_text(result,encoding='utf-8',newline='\n')
    if '--smoke' in sys.argv:
        import tempfile
        temp = Path(tempfile.mkdtemp(prefix='pear-viewer-')) / 'smoke.html'
        temp.write_text(result.replace('</body>', '<script>'+read('smoke.js')+'</script></body>'), encoding='utf-8')
        print(temp)
