"""Assembles the intro video "Keys" from the Blender renders, the voice lines and the sound effects.
python3 video/edit/assemble.py OUT.mp4 [film_real.mp4] [--subs]
Picture: film.mp4 (the person's eyes), then a title card. pov.mp4 (Mochi's camera) can be cut in at
film frame 150 by setting POV_S, but it is left out: from Mochi's side the person would have to be seen. Sound: the voice lines in media/video/keys/voice/ (skipped while missing), the effects in
media/video/keys/sfx/, a soft synthesized music bed (media/video/keys/music/, from make_audio.py) ducked under the voices, Spanish subtitles only with --subs (Mochi in cyan, the person in white)."""
import subprocess, sys, pathlib, tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
K = ROOT / 'media' / 'video' / 'keys'
OUT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else '/tmp/keys_intro.mp4')
FILM = K / (sys.argv[2] if len(sys.argv) > 2 else 'film.mp4')   # film_real.mp4 for the Cycles render
SUBS = '--subs' in sys.argv                     # off by default: the owner does not want subtitles
FPS, INSERT, POV_S, TITLE_S = 24, 150, 0.0, 4.0   # POV_S 0: no cut to Mochi's camera (it would show the person)
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'


def t(frame):
    """Film frame to seconds in the edit (after the Mochi-camera insert, everything shifts by its length)."""
    return frame / FPS + (POV_S if frame >= INSERT else 0)


def dur(p):
    return float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(p)]))


FILM_END = round(dur(FILM) * FPS)
SWAP, WINGS = 680, 680 + 168 + 2   # film frames, after shot D grew by 110 (keys.py S)
# (file, film frame, Spanish subtitle, speaker): frames match LINES in video/blender/keys.py
VOICE = [('person_keys', 14, '¿Dónde están mis llaves...?', 'p'),
         ('mochi_behind_the_mug', 196, '¡Detrás de la taza!', 'm'),
         ('person_thanks', 286, '¡Gracias, Mochi!', 'p'),
         ('person_back_late', 340, 'Vuelvo tarde esta noche.', 'p'),
         ('mochi_forecast', 404, 'El pronóstico dice que esta noche hará frío. Lleva tu chaqueta.', 'm'),
         ('person_good_call', 494, 'Bien pensado, Mochi.', 'p'),
         ('mochi_wait_up', 580, 'Te espero despierto.', 'm'),
         ('person_night_shift', 676, 'Turno de noche, entonces.', 'p'),
         ('mochi_keep_watch', FILM_END - 100, 'Yo vigilo.', 'm')]
SFX = [('power_on', 46), ('curious', 150), ('found_it', 178), ('soft_whirr', 198), ('happy', 276),
       ('sad', 556), ('soft_whirr', 650)]
SFX += [('snap', SWAP + f + 12) for f in (18, 30, 42, 50)] + [('snap', SWAP + f + 10) for f in (100, 110, 122, 134)]
SFX += [('happy', WINGS + 66), ('soft_whirr', WINGS + 68), ('snap', FILM_END - 50)]   # last: the light switch
ins = [(f'sfx/{n}.wav', t(f)) for n, f in SFX]
ins += [(f'voice/{n}.mp3', t(f)) for n, f, _, _ in VOICE if (K / 'voice' / f'{n}.mp3').exists()]

tmp = pathlib.Path(tempfile.mkdtemp())
# subtitles (ASS): Mochi cyan, person white
ass = ['[Script Info]', 'PlayResX: 1280', 'PlayResY: 720', '', '[V4+ Styles]',
       'Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, BorderStyle, Outline, Shadow, Alignment, MarginV',
       'Style: p,DejaVu Sans,34,&H00FFFFFF,&H00000000,1,2,1,2,40',
       'Style: m,DejaVu Sans,34,&H00FFE08A,&H00000000,1,2,1,2,40', '', '[Events]',
       'Format: Layer, Start, End, Style, Text']
ts = lambda s: f'{int(s // 3600)}:{int(s % 3600 // 60):02d}:{s % 60:05.2f}'
for n, f, text, who in VOICE:
    a = t(f); ass.append(f'Dialogue: 0,{ts(a)},{ts(a + 2.2)},{who},{text}')
(tmp / 'subs.ass').write_text('\n'.join(ass), encoding='utf-8')

total = t(FILM_END) + TITLE_S
title = ("drawtext=fontfile={f}:text='Mochi':fontsize=110:fontcolor=white:x=(w-tw)/2:y=h/2-130,"
         "drawtext=fontfile={f}:text='It sees you, hears you, talks back.':fontsize=40:fontcolor=0x8AE0FF:x=(w-tw)/2:y=h/2+10,"
         "drawtext=fontfile={f}:text='Mochi talks thanks to ElevenLabs  ·  Skins made with Meshy':fontsize=28:fontcolor=0xBBBBBB:x=(w-tw)/2:y=h/2+80,"
         "drawtext=fontfile={f}:text='Meshy Z-Axis Awards 2027':fontsize=24:fontcolor=0x888888:x=(w-tw)/2:y=h/2+125").format(f=FONT)
inputs = ['-i', str(FILM), '-i', str(K / 'pov.mp4')]
for p, _ in ins: inputs += ['-i', str(K / p)]
if POV_S:
    v = (f"[0:v]trim=end_frame={INSERT},setpts=PTS-STARTPTS[a];[1:v]trim=duration={POV_S},setpts=PTS-STARTPTS[b];"
         f"[0:v]trim=start_frame={INSERT},setpts=PTS-STARTPTS[c];color=black:s=1280x720:r={FPS}:d={TITLE_S},{title}[d];"
         f"[a][b][c][d]concat=n=4:v=1:a=0,format=yuv420p" + (f",subtitles={tmp / 'subs.ass'}" if SUBS else '') + "[v]")
else:
    v = (f"[0:v]setpts=PTS-STARTPTS[c];color=black:s=1280x720:r={FPS}:d={TITLE_S},{title}[d];"
         f"[c][d]concat=n=2:v=1:a=0,format=yuv420p" + (f",subtitles={tmp / 'subs.ass'}" if SUBS else '') + "[v]")
au = []
for i, (p, s) in enumerate(ins):
    ms = int(s * 1000)
    if p.startswith('voice'):
        # each line eases in and sits in the room: a short fade-in and a faint early reflection
        fx = ',highpass=f=180,lowpass=f=7000' if p.startswith('voice/mochi') else ''   # a small speaker
        fx += ',afade=t=in:d=0.06,aecho=0.9:0.6:28|47:0.14|0.08'
        vol = 1.0
    else:
        fx = ''; vol = 0.07 if 'whirr' in p else 0.28                  # the wheel motor stays in the background
    au.append(f'[{i + 2}:a]aformat=sample_rates=44100:channel_layouts=stereo,volume={vol}{fx},adelay={ms}|{ms}[s{i}]')
vo = [f'[s{i}]' for i, (p, _) in enumerate(ins) if p.startswith('voice')]
fx_ = [f'[s{i}]' for i, (p, _) in enumerate(ins) if not p.startswith('voice')]
mi = len(ins) + 2   # the music input
# the music dips BEFORE each line starts (0.5 s ahead, a 0.4 s ramp) and comes back after it ends
MUSIC, UNDER, LEAD, RAMP = 0.38, 0.3, 0.5, 0.4      # bed level, fraction kept under a voice, lead, ramp (s)
win = [f"clip(min((t-{s - LEAD - RAMP:.3f})/{RAMP},({s + dur(K / p) + 0.25 + RAMP:.3f}-t)/{RAMP}),0,1)"
       for p, s in ins if p.startswith('voice')]
duck = win[0]
for w in win[1:]: duck = f'max({duck},{w})'
gain = f"{MUSIC}*(1-{1 - UNDER}*{duck})"
a = (';'.join(au) + ';' + ''.join(vo) + f'amix=inputs={len(vo)}:normalize=0,apad[vo];'
     + ''.join(fx_) + f'amix=inputs={len(fx_)}:normalize=0,apad[fx];'
     # the Mochi theme (video/edit/make_audio.py), lowered ahead of every line
     + f"[{mi}:a]aformat=sample_rates=44100:channel_layouts=stereo,volume='{gain}':eval=frame,apad[md];"
     + f'[vo][fx][md]amix=inputs=3:normalize=0,atrim=end={total},alimiter=limit=0.95[au]')
inputs += ['-i', str(K / 'music' / 'theme_happy.wav')]
subprocess.run(['ffmpeg', '-v', 'error', '-y', *inputs, '-filter_complex', v + ';' + a, '-map', '[v]', '-map', '[au]',
                '-c:v', 'libx264', '-crf', '20', '-c:a', 'aac', '-b:a', '160k', '-t', f'{total:.2f}', str(OUT)], check=True)
print(OUT, f'{total:.1f} s', 'voices:', sum(1 for p, _ in ins if p.startswith('voice')))
