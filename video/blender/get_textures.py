"""Downloads the CC0 textures and the sky used by the "real" look from Poly Haven (polyhaven.com),
1k JPGs, into video/blender/textures/<slot>/. python3 video/blender/get_textures.py"""
import json, pathlib, urllib.request

DEST = pathlib.Path(__file__).resolve().parent / 'textures'
SLOTS = {'desk': 'wood_table_001', 'floor': 'laminate_floor_02', 'wall': 'painted_plaster_wall',
         'fabric': 'fabric_pattern_07'}
SKY = 'kloofendal_48d_partly_cloudy_puresky'
MAPS = {'diff': (('Diffuse', 'col_1'), 'diff'), 'rough': (('Rough',), 'rough'), 'nor': (('nor_gl',), 'nor')}


def get(url, dst):
    req = urllib.request.Request(url, headers={'User-Agent': 'mochi-video-textures'})
    dst.parent.mkdir(parents=True, exist_ok=True); dst.write_bytes(urllib.request.urlopen(req).read()); print(dst)


for slot, asset in SLOTS.items():
    files = json.load(urllib.request.urlopen(urllib.request.Request(
        f'https://api.polyhaven.com/files/{asset}', headers={'User-Agent': 'mochi-video-textures'})))
    for key, (names, out) in MAPS.items():
        # some assets (fabric_pattern_07) name their colour map col_1 instead of Diffuse
        name = next((n for n in names if n in files), None)
        if name: get(files[name]['1k']['jpg']['url'], DEST / slot / f'{out}.jpg')
files = json.load(urllib.request.urlopen(urllib.request.Request(
    f'https://api.polyhaven.com/files/{SKY}', headers={'User-Agent': 'mochi-video-textures'})))
get(files['hdri']['1k']['hdr']['url'], DEST / 'sky.hdr')
