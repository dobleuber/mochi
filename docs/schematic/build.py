"""Draws the wiring sheets for Mochi's table test: python3 docs/schematic/build.py [en|es] [out dir]
Needs node with playwright (Chromium) to print the PDF and the PNG pages. The pins here and in docs/wiring.md must agree."""
import pathlib, subprocess, sys, tempfile

LANG = sys.argv[1] if len(sys.argv) > 1 else "en"
OUT = pathlib.Path(sys.argv[2] if len(sys.argv) > 2 else pathlib.Path(__file__).parent).resolve()
W, H = 1120, 836
V5, BAT, V3, GND = "#d62828", "#8b1e5b", "#e8870a", "#222222"
DAT, CLK, CS, DC, RST, SDA, SCL, TX, MOT, SPK, SIG = ("#1769c2", "#0a8f8f", "#6a3fc0", "#2b8a3e", "#a0522d", "#1769c2", "#0a8f8f",
                                                    "#2b8a3e", "#6a3fc0", "#a0522d", "#1769c2")


def t(en, es):
    return es if LANG == "es" else en


def text(x, y, s, size=13, color="#111", anchor="start", weight=400):
    return (f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" text-anchor="{anchor}" font-weight="{weight}" '
            f'paint-order="stroke" stroke="#fff" stroke-width="3" stroke-linejoin="round">{s}</text>')


def rect(x, y, w, h, fill="#f4f6f8", stroke="#444", r=6, sw=1.5):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'


def part(x, y, w, h, title, sub="", fill="#f4f6f8"):
    s = rect(x, y, w, h, fill) + text(x + w / 2, y + 20, title, 14, anchor="middle", weight=700)
    return s + (text(x + w / 2, y + 36, sub, 11, "#555", "middle") if sub else "")


def wire(color, *pts, w=3, dash=""):
    d = "M" + " L".join(f"{x} {y}" for x, y in pts)
    return (f'<path d="{d}" fill="none" stroke="#fff" stroke-width="{w + 3}"/><path d="{d}" fill="none" stroke="{color}" '
            f'stroke-width="{w}" stroke-linejoin="round" stroke-dasharray="{dash}"/>')


def dot(x, y, color="#222", r=5):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{color}" stroke="#fff" stroke-width="1"/>'


def pin(x, y, name, side="l", color="#222", size=12):
    """A pin on the edge of a part, its name inside."""
    return dot(x, y, color) + text(x + (10 if side == "l" else -10), y + 4, name, size, anchor="start" if side == "l" else "end", weight=600)


def tag(x, y, s, color, anchor="middle"):
    w = len(s) * 7.2 + 12
    x0 = x - w / 2 if anchor == "middle" else x if anchor == "start" else x - w
    return rect(x0, y - 10, w, 20, "#fff", color, 4, 1.5) + text(x0 + w / 2, y + 4.5, s, 12, color, "middle", 700)


def note(x, y, w, h, title, body, color="#1769c2", size=12.5):
    items = "".join(f"<li>{b}</li>" for b in body)
    return (f'<foreignObject x="{x}" y="{y}" width="{w}" height="{h}"><div xmlns="http://www.w3.org/1999/xhtml" class="note" '
            f'style="border-color:{color};font-size:{size}px"><b style="color:{color}">{title}</b><ul>{items}</ul></div></foreignObject>')


def resistor(x, y, label, vertical=True):
    if vertical:
        return rect(x - 7, y - 20, 14, 40, "#fff", "#222", 2) + text(x + 13, y + 5, label, 12, weight=700)
    return rect(x - 20, y - 7, 40, 14, "#fff", "#222", 2) + text(x, y - 13, label, 12, anchor="middle", weight=700)


def ground(x, y):
    return "".join(f'<path d="M{x - a} {y + i * 5} H{x + a}" stroke="#222" stroke-width="2.5"/>' for i, a in enumerate((11, 7, 3)))


# ---------------------------------------------------------------- 1 the Pico
def pico():
    s = []
    px, py, w = 300, 100, 180
    s.append(rect(px, py, w, 560, "#dff1e4", "#2b8a3e", 8) + rect(px + 60, py - 14, 60, 34, "#ccc") + text(px + w / 2, py + 7, "USB", 12, anchor="middle", weight=700))
    s.append(text(px + w / 2, 138, t("seen from above", "vista desde arriba"), 11.5, "#555", "middle") + text(px + w / 2, 154, t("(the chip's side)", "(el lado del chip)"), 11.5, "#555", "middle"))
    s.append(text(px + w / 2, 409, "Raspberry Pi Pico", 13.5, anchor="middle", weight=700))
    use = {6: ("GP4", SDA), 7: ("GP5", SCL), 8: ("GND", GND), 22: ("GP17", CS), 24: ("GP18", CLK), 25: ("GP19", DAT), 26: ("GP20", CS), 27: ("GP21", DC), 29: ("GP22", RST),
           31: ("GP26", SIG), 33: ("AGND", GND), 36: ("3V3 OUT", V3), 38: ("GND", GND)}
    pos = {n: ((px, py + 40 + (n - 1) * 26.5) if n <= 20 else (px + w, py + 40 + (40 - n) * 26.5)) for n in range(1, 41)}
    xl, xr, ye = 640, 900, [330 + i * 36 for i in range(8)]                  # the eyes' left edges, their rows
    vcc, gnd, cs, rst, dc, sda, sck, led = ye
    at = lambda n: pos[n][1]
    # microphone, distance sensor, USB
    s.append(part(640, 78, 220, 128, "MAX9814", ""))
    s.append(wire(SIG, pos[31], (510, at(31)), (510, 176), (640, 176)) + wire(GND, pos[33], (530, at(33)), (530, 146), (640, 146)))
    s.append(part(40, 200, 170, 170, "VL53L0X", t("distance", "distancia")))
    s.append(wire(V3, pos[36], (560, at(36)), (560, 62), (240, 62), (240, 246), (210, 246)) + wire(V3, (560, 116), (640, 116)))
    for n, nm, c in ((6, "SDA", SDA), (7, "SCL", SCL), (8, "GND", GND)):
        s.append(wire(c, pos[n], (210, at(n))) + pin(210, at(n), nm, "r", c))
    s.append(pin(210, 246, "VIN", "r", V3) + dot(560, 116, V3))
    for y, nm, c in ((116, "VDD", V3), (146, "GND", GND), (176, "OUT", SIG)):
        s.append(pin(640, y, nm, color=c))
    s.append(text(740, 120, t("GAIN: empty", "GAIN: vacío"), 12, "#777") + text(740, 142, t("A/R (or AR): empty", "A/R (o AR): vacío"), 12, "#777") + text(740, 180, t("microphone", "micrófono"), 12, "#555"))
    s.append(wire("#555", (px + 60, 100), (180, 100), w=6) + part(40, 78, 140, 50, "Raspberry Pi", t("any USB port", "cualquier puerto USB"), "#e9f3ea"))
    s.append(text(265, 90, t("USB cable", "cable USB"), 11.5, "#555", "middle", 700))
    # eyes
    s.append(part(xl, 272, 180, 350, t("LEFT eye", "Ojo IZQUIERDO"), t("Mochi's own left", "la izquierda de Mochi")))
    s.append(part(xr, 272, 180, 350, t("RIGHT eye", "Ojo DERECHO"), t("Mochi's own right", "la derecha de Mochi")))
    s.append(wire(GND, pos[38], (580, at(38)), (580, gnd), (xl, gnd)) + wire(V3, (560, at(36)), (560, vcc), (xl, vcc)) + dot(560, at(36), V3))
    s.append(wire(RST, pos[29], (560, at(29)), (560, rst), (xl, rst)) + wire(DC, pos[27], (560, at(27)), (560, dc), (xl, dc)))
    s.append(wire(DAT, pos[25], (575, at(25)), (575, sda), (xl, sda)) + wire(CLK, pos[24], (590, at(24)), (590, sck), (xl, sck)))
    s.append(wire(CS, pos[22], (604, at(22)), (604, cs), (xl, cs)) + wire(CS, pos[26], (535, at(26)), (535, 642), (864, 642), (864, cs), (xr, cs), dash="9 4"))
    for y, nm, c in zip(ye, ("VCC", "GND", "CS", "RESET", "A0/DC", "SDA", "SCK", "LED"), (V3, GND, CS, RST, DC, DAT, CLK, V3)):
        if nm not in ("CS", "LED"):
            s.append(wire(c, (xl + 180, y), (xr, y)) + dot(xl + 180, y, c))
        s.append(pin(xl, y, nm, color=c) + pin(xr, y, nm, color=c))
    for x in (xl, xr):
        s.append(wire(V3, (x - 20, vcc), (x - 20, led), (x, led), w=2.5) + dot(x - 20, vcc, V3) + dot(x, led, V3))
    for n, (x, y) in pos.items():
        nm, c = use.get(n, ("", "#bbb"))
        left = n <= 20
        s.append(dot(x, y, c, 7 if nm else 5) + text(x + (13 if left else -13), y + 4, (f"{n} · {nm}" if left else f"{nm} · {n}") if nm else n, 12.5 if nm else 10,
                                                      c if nm else "#999", "start" if left else "end", 700 if nm else 400))
    s.append(note(40, 392, 235, 262, t("Joining the wires", "Cómo unir los cables"), [
        t("The Pico and the displays already have pins: use jumper wires, or solder the wires <b>to those pins</b>.",
          "La Pico y las pantallas ya tienen pines: usa cables con conector o suelda los cables <b>a esos pines</b>."),
        t("Do not cut any pin yet.", "No cortes ningún pin todavía."),
        t("3V3 (36) and GND have several wires: join them on a breadboard or in one joint.", "El 3V3 (36) y GND llevan varios cables: únelos en una protoboard o en un solo empalme."),
        t("Wires under 20 cm to the displays.", "Cables de menos de 20 cm a las pantallas.")], DC, 12))
    s.append(note(40, 672, 345, 120, t("The eyes", "Los ojos"), [
        t("Six wires go to the left eye and carry on to the right one. CS is separate: 22 left, 26 right (dashed).",
          "Seis cables llegan al ojo izquierdo y siguen al derecho. El CS va aparte: 22 al izquierdo, 26 al derecho (a rayas)."),
        t("LED is joined to VCC on each board. The TF- or SD pins stay empty.", "LED se une con VCC en cada placa. Los pines TF- o SD quedan vacíos.")], CS, 12))
    s.append(note(395, 672, 335, 120, t("Careful", "Cuidado"), [
        t("<b>Everything runs on 3.3 V from pin 36.</b> Never use pins 39 and 40: they carry 5 V.", "<b>Todo va a los 3,3 V del pin 36.</b> No uses los pines 39 y 40: llevan 5 V."),
        t("Mark pin 1, beside the USB. Turned over, left and right swap.", "Marca el pin 1, junto al USB. Al voltearla, izquierda y derecha se invierten.")], V5, 12))
    s.append(note(740, 672, 345, 120, t("Not measured yet", "Sin medir todavía"), [
        t("The Pico gives at most 300 mA at 3.3 V. The displays' makers do not publish what they draw: if it gets hot or restarts, unplug it and tell me.",
          "La Pico da como máximo 300 mA a 3,3 V. No hay dato oficial de cuánto gastan estas pantallas: si se calienta o se reinicia, desconéctala y avísame.")], "#777", 12))
    return s


# ---------------------------------------------------------------- 2 the Crickit
def crickit():
    s = [rect(330, 84, 170, 470, "#e9f3ea", "#2b8a3e", 8), text(415, 106, "CRICKIT", 15, "#2b8a3e", "middle", 700)]
    # motors
    for k, (y, nm, m) in enumerate(((140, "MOTOR 1", t("LEFT motor", "Motor IZQUIERDO")), (200, "MOTOR 2", t("RIGHT motor", "Motor DERECHO")))):
        s.append(part(40, y - 18, 180, 52, m, "N20"))
        for dy in (-6, 18):
            s.append(wire(MOT, (220, y + dy), (330, y + dy)) + dot(220, y + dy, MOT) + dot(330, y + dy, MOT))
        s.append(text(342, y + 10, nm, 12.5, weight=700))
    s.append(text(275, 250, t("GND between them: empty", "GND del medio: vacío"), 9.5, "#777", "middle"))
    # servo
    s.append(part(40, 268, 180, 100, t("Head servo", "Servo de la cabeza"), "TS90A"))
    for y, n, c, cn in ((312, "SIGNAL", "#e0a000", t("orange", "naranja")), (332, "5V", V5, t("red", "rojo")), (352, "GND", "#7a4a20", t("brown", "café"))):
        s.append(wire(c, (220, y), (330, y)) + pin(220, y, cn, "r", c) + pin(330, y, ("SERVO 1  " if n == "SIGNAL" else "") + n, color=c))
    # speaker
    s.append(part(40, 382, 180, 66, t("Speaker", "Parlante"), "8 Ω 0.5 W"))
    for y, n in ((404, "SPEAKER +"), (426, "SPEAKER −")):
        s.append(wire(SPK, (220, y), (330, y)) + dot(220, y, SPK) + pin(330, y, n, color=SPK))
    # power
    s.append(part(40, 476, 180, 100, t("5 V wall adapter", "Adaptador de 5 V"), t("2 A or more, plug 5.5 × 2.1 mm", "2 A o más, enchufe 5,5 × 2,1 mm")))
    s.append(wire(V5, (220, 540), (300, 540), (300, 452), (330, 452), w=5) + dot(220, 540, V5, 6) + dot(330, 452, V5, 6))
    s.append(text(342, 456, t("round jack", "enchufe redondo"), 12, V5, weight=700) + text(210, 545, t("+ in the centre", "+ en el centro"), 12, V5, "end", 700))
    s[0] = rect(330, 84, 170, 390, "#e9f3ea", "#2b8a3e", 8)
    # TCRT circuit, twice
    s.append(text(810, 76, t("Edge sensors, can wait: this circuit twice (bare TCRT5000)", "Sensores de borde, pueden esperar: este circuito dos veces (TCRT5000 suelto)"), 14, anchor="middle", weight=700))
    s.append(wire(V3, (500, 130), (900, 130)) + pin(500, 130, "3.3V", "r", V3))
    s.append(wire(GND, (500, 400), (900, 400)) + pin(500, 400, "GND", "r"))
    s.append(wire(SIG, (500, 238), (690, 238)) + pin(500, 238, "SIGNAL 1", "r", SIG))
    s.append(text(488, 256, t("(2 on the other)", "(2 en el otro)"), 10.5, SIG, "end", 700))
    s.append(wire(V3, (690, 130), (690, 160)) + resistor(690, 180, "10 kΩ") + wire(SIG, (690, 200), (690, 290)) + dot(690, 130, V3) + dot(690, 238, SIG))
    s.append(wire(V3, (900, 130), (900, 180)) + resistor(900, 200, "150 Ω") + wire("#222", (900, 220), (900, 290)))
    s.append(rect(640, 270, 310, 100, "#f4f6f8", "#444"))
    s.append('<g stroke="#222" stroke-width="3" fill="none"><path d="M672 300 V342 M690 270 V298 L672 312 M672 328 L690 344 V370"/><path d="M900 270 V304 M900 336 V370 M884 336 H916"/></g>')
    s.append('<path d="M884 304 H916 L900 336 Z" fill="#222"/><path d="M690 344 l-12 -4 l7 -8 z" fill="#222"/>')
    s.append(wire(GND, (690, 370), (690, 400)) + wire(GND, (900, 370), (900, 400)) + dot(690, 400) + dot(900, 400))
    s += [text(702, 288, "C", 13, weight=700), text(702, 362, "E", 13, weight=700), text(912, 288, "A", 13, weight=700), text(912, 362, "K", 13, weight=700),
          text(790, 312, t("light sensor", "sensor de luz"), 12, "#555", "middle"), text(790, 334, t("infrared LED", "LED infrarrojo"), 12, "#555", "middle"),
          text(722, 312, "←", 14, "#555"), text(868, 334, "→", 14, "#555")]
    # pinout, top view
    s.append('<path d="M985 160 H1068 L1088 190 V230 L1068 260 H985 Z" fill="#333"/>')
    s.append('<circle cx="1010" cy="210" r="17" fill="#111" stroke="#888"/><circle cx="1055" cy="210" r="17" fill="#345" stroke="#888"/>')
    for x, y, n in ((1010, 180, "C"), (1010, 250, "E"), (1055, 180, "A"), (1055, 250, "K")):
        s.append(f'<text x="{x}" y="{y}" fill="#fff" font-size="15" font-weight="700" text-anchor="middle">{n}</text>')
    s.append(text(1035, 284, t("lenses facing you,", "lentes hacia ti,"), 11, anchor="middle") + text(1035, 299, t("cut corners right", "punta a la derecha"), 11, anchor="middle"))
    s.append(note(520, 425, 280, 200, t("If yours are modules (4 pins)", "Si los tuyos son módulos (4 pines)"), [
        t("No resistors. VCC → 3.3V, GND → GND, <b>AO</b> → SIGNAL 1 or 2. DO stays empty.", "Sin resistencias. VCC → 3.3V, GND → GND, <b>AO</b> → SIGNAL 1 o 2. DO queda vacío."),
        t("With only 3 pins there is no AO: tell me.", "Si solo tiene 3 pines no hay AO: avísame."),
        t("Always 3.3 V, never 5 V: their signal goes straight into the Crickit.", "Siempre a 3,3 V, nunca a 5 V: su señal entra directo al Crickit.")], V3, 12))
    s.append(note(810, 425, 280, 200, t("How it behaves", "Cómo se comporta"), [
        t("Table under it: low voltage. Edge: near 3.3 V.", "Con mesa debajo: voltaje bajo. En el borde: cerca de 3,3 V."),
        t("A broken signal wire also reads as an edge, so Mochi stops.", "Si se corta el cable de señal también lee borde, así que Mochi se detiene."),
        t("The resistors can go on a breadboard or be soldered beside each sensor.", "Las resistencias pueden ir en una protoboard o soldadas junto a cada sensor.")], SIG, 12))
    s.append(note(40, 640, 510, 128, t("Terminals", "Borneras"), [
        t("If a wheel turns the wrong way, swap that motor's two wires. Nothing breaks.", "Si una rueda gira al revés, intercambia los dos cables de ese motor. No se daña nada."),
        t("The speaker has no polarity. Neither of its wires goes to GND.", "El parlante no tiene polaridad. Ninguno de sus cables va a GND."),
        t("Go by what is printed on the Crickit. SIGNAL has sockets: solder those wires to male pins.", "Guíate por lo impreso en el Crickit. SIGNAL trae huecos: suelda esos cables a pines macho.")], MOT, 12))
    s.append(note(565, 640, 525, 128, t("The Raspberry, with the Crickit pressed on", "La Raspberry, con el Crickit puesto a presión"), [
        t("<b>Its own supply on USB-C</b>, at the same time as the adapter in the Crickit.", "<b>Su propio cargador en el USB-C</b>, a la vez que el adaptador en el Crickit."),
        t("Pico: a normal USB cable to any of its USB ports (sheet 1).", "Pico: un cable USB normal a cualquiera de sus puertos USB (hoja 1)."),
        t("Camera: its ribbon in the connector marked CAMERA. Plug it with everything off.", "Cámara: su cinta en el conector CAMERA. Conéctala con todo apagado."),
        t("<b>Nothing is soldered</b> to the Raspberry or to the Crickit's 40 holes.", "<b>No se suelda nada</b> a la Raspberry ni a los 40 agujeros del Crickit.")], DC, 12))
    return s


# ---------------------------------------------------------------- 3 steps
def steps():
    ready = "git clone https://github.com/dobleuber/mochi\npython3 -m venv --system-site-packages ~/env\nsource ~/env/bin/activate\npip install mpremote pyserial adafruit-circuitpython-crickit"
    todo = [
        t("<b>Raspberry, once.</b> In /boot/firmware/config.txt:<pre>dtparam=i2c_arm=on\ndtoverlay=max98357a,sdmode-pin=16</pre>In a terminal, then restart it:",
          "<b>Raspberry, una sola vez.</b> En /boot/firmware/config.txt:<pre>dtparam=i2c_arm=on\ndtoverlay=max98357a,sdmode-pin=16</pre>En una terminal, y después reiníciala:") + f"<pre>{ready}</pre>",
        t("<b>Pico's program,</b> before wiring it. Hold BOOTSEL while you plug its USB into a computer: a drive called RPI-RP2 appears. Copy onto it the MicroPython file from micropython.org/download/RPI_PICO. Then plug it into the Raspberry:",
          "<b>Programa de la Pico,</b> antes de cablearla. Mantén BOOTSEL mientras conectas su USB a un computador: aparece una unidad RPI-RP2. Copia ahí el archivo de MicroPython de micropython.org/download/RPI_PICO. Después conéctala a la Raspberry:")
        + "<pre>cd mochi/firmware; source ~/env/bin/activate\nmpremote cp head_pico/*.py :\nmpremote reset</pre>",
        t("<b>Wire sheet 1</b> with the USB unplugged and do check A.", "<b>Cablea la hoja 1</b> con el USB desconectado y haz la prueba A."),
        t("<b>Pico to the Raspberry,</b> no adapter in the Crickit yet:", "<b>La Pico a la Raspberry,</b> todavía sin el adaptador del Crickit:")
        + "<pre>python3 bench_test.py eyes\npython3 bench_test.py distance\npython3 bench_test.py mic</pre>",
        t("<b>Wire sheet 2</b> with everything off. Check B, then the adapter into the Crickit, its switch ON, and one by one:",
          "<b>Cablea la hoja 2</b> con todo apagado. Prueba B, después el adaptador al Crickit, su interruptor en ON, y de a uno:")
        + "<pre>python3 bench_test.py speaker\npython3 bench_test.py servo\npython3 bench_test.py motors</pre>"]
    checks = [
        ("A", t("Pico unplugged. Continuity: 36 with 38", "Pico desconectada. Continuidad: 36 con 38"), t("no steady beep", "no pita de forma continua")),
        ("B", t("Adapter alone, in the wall. Voltage: centre of the plug (+) to its outside (−)", "El adaptador solo, en la pared. Voltaje: centro del enchufe (+) con la parte de afuera (−)"), t("4.8 to 5.3 V, and not negative", "4,8 a 5,3 V, y no negativo"))]
    expect = [
        ("eyes", t("left eye red, right eye blue, white bar at the top; then they look around and wink", "ojo izquierdo rojo, derecho azul, barra blanca arriba; después miran a los lados y guiñan")),
        ("distance", t("the numbers follow your hand", "los números siguen tu mano")),
        ("mic", t("frames lost 0, and your voice is clear in mic_test.wav", "frames lost 0, y tu voz se oye clara en mic_test.wav")),
        ("speaker", t("three notes going up", "tres notas que suben")),
        ("servo", t("small moves around the middle. Rod not connected", "movimientos cortos alrededor del centro. Biela sin conectar")),
        ("motors", t("left then right, forwards then backwards, wheels in the air", "izquierdo y luego derecho, adelante y atrás, ruedas en el aire")),
        ("edges", t("if you wired them: low on the table, near 3.3 V past the edge", "si los cableaste: bajo sobre la mesa, cerca de 3,3 V fuera del borde"))]
    labels = [
        (t("Displays", "Pantallas"), "VCC, GND, CS, RESET, A0 " + t("or", "o") + " DC, SDA, SCK, LED"),
        ("MAX9814", "VDD, GND, OUT"),
        ("VL53L0X", t("VIN (or VCC), GND, SDA, SCL", "VIN (o VCC), GND, SDA, SCL")),
        (t("Adapter", "Adaptador"), t("output 5 V ⎓, 2 A or more, + in the centre. Never 9 or 12 V", "salida 5 V ⎓, 2 A o más, + en el centro. Nunca 9 ni 12 V")),
        ("Pico", t("“Pico” or “Pico W”: tell me which", "«Pico» o «Pico W»: dime cuál"))]
    li = "".join(f"<li>{x}</li>" for x in todo)
    ck = "".join(f"<tr><td class='k'>{a}</td><td>{b}</td><td><b>{c}</b></td></tr>" for a, b, c in checks)
    two = lambda rows: "".join(f"<tr><td><b>{a}</b></td><td>{b}</td></tr>" for a, b in rows)
    return [f'<foreignObject x="40" y="62" width="530" height="725"><div xmlns="http://www.w3.org/1999/xhtml" class="col"><h2>{t("Steps", "Pasos")}</h2><ol>{li}</ol></div></foreignObject>',
            f'<foreignObject x="595" y="62" width="485" height="725"><div xmlns="http://www.w3.org/1999/xhtml" class="col"><h2>{t("Checks with the multimeter", "Pruebas con el multímetro")}</h2><table>{ck}</table>'
            f'<h2>{t("What you should see", "Qué debes ver")}</h2><table>{two(expect)}</table>'
            f'<h2>{t("Confirm on your boards first", "Confirma primero en tus placas")}</h2><table>{two(labels)}</table>'
            f'<p>{t("If a label is different from the sheet, stop and ask: the label on the board wins.", "Si una etiqueta no coincide con la hoja, no conectes y pregúntame: manda lo que diga la placa.")}</p></div></foreignObject>']


SHEETS = [(pico, t("Pico: eyes, microphone and distance sensor", "Pico: ojos, micrófono y sensor de distancia")),
          (crickit, t("Crickit: motors, servo, speaker and power", "Crickit: motores, servo, parlante y alimentación")),
          (steps, t("Steps and checks", "Pasos y pruebas"))]
CONFIRM = t("No maker's document, confirm on the board", "Sin documento del fabricante, confirma en tu placa")
SOURCES = [
    (t("Raspberry Pi Pico pinout and datasheet (pins; 3V3 OUT under 300 mA); GC9A01A datasheet (3.3 V); MAX9814 datasheet (Analog Devices); VL53L0X datasheet (ST)",
       "plano de pines y ficha de la Raspberry Pi Pico (pines; 3V3 OUT, menos de 300 mA); ficha del GC9A01A (3,3 V); ficha del MAX9814 (Analog Devices); ficha del VL53L0X (ST)"),
     t("the boards of the displays, the microphone and the distance sensor.", "las placas de las pantallas, del micrófono y del sensor de distancia.")),
    (t("Adafruit's guides “Crickit HAT for Raspberry Pi” and “Powering Crickit” and the HAT's schematic (learn.adafruit.com); TCRT5000 datasheet (Vishay); raspberrypi.com, camera",
       "guías de Adafruit «Crickit HAT for Raspberry Pi» y «Powering Crickit», y esquema del HAT (learn.adafruit.com); ficha del TCRT5000 (Vishay); raspberrypi.com, cámara"),
     t("the servo's colours, the adapter and any TCRT5000 module.", "los colores del servo, el adaptador y los módulos TCRT5000.")),
    (t("Adafruit's Crickit HAT guide (Python, sound); MicroPython documentation (mpremote); Raspberry Pi Pico datasheet (BOOTSEL)",
       "guía de Adafruit del Crickit HAT (Python, sonido); documentación de MicroPython (mpremote); ficha de la Raspberry Pi Pico (BOOTSEL)"),
     t("the list at the right. The programs ran in a simulator, not yet on Mochi's boards.", "la lista de la derecha. Los programas se probaron en un simulador, todavía no en tus placas."))]
CSS = """@page{size:297mm 210mm;margin:0}*{box-sizing:border-box}body{margin:0;font-family:Inter,'DejaVu Sans',Arial,sans-serif}
svg{display:block;width:297mm;height:210mm;page-break-after:always;font-family:inherit}svg:last-child{page-break-after:auto}
.note{border-left:4px solid;padding:2px 8px;line-height:1.32}.note ul{margin:3px 0 0;padding-left:15px}.note li{margin-bottom:3px}
pre{font:600 12px 'JetBrains Mono','DejaVu Sans Mono',monospace;background:#f1f3f5;padding:5px 8px;margin:4px 0;white-space:pre-wrap}
.src{font-size:11px;line-height:1.4;color:#444;border-top:1px solid #ccc;padding-top:3px}
.col h2{font-size:17px;margin:4px 0 8px}.col li{margin-bottom:7px;padding-left:4px}.col{font-size:13px;line-height:1.34}.col ol{padding-left:22px;margin:0}
table{border-collapse:collapse;width:100%;font-size:13px}td{border-bottom:1px solid #ccc;padding:5px 6px;vertical-align:top}.k{font-weight:800;color:#d62828;font-size:16px}"""


def main():
    pages = ""
    for i, (f, title) in enumerate(SHEETS, 1):
        pages += (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}"><rect width="{W}" height="{H}" fill="#fff"/>' + text(40, 42, f"{i}. {title}", 22, weight=800)
                  + text(W - 40, 42, f"Mochi · {t('table test', 'prueba en la mesa')} · 2026-12-27 · {i}/{len(SHEETS)}", 12, "#777", "end") + "".join(f())
                  + f'<foreignObject x="40" y="796" width="1040" height="38"><div xmlns="http://www.w3.org/1999/xhtml" class="src"><b>{t("Sources", "Fuentes")}:</b> {SOURCES[i - 1][0]}.<br/>'
                  + f'<b style="color:#c33">{CONFIRM}:</b> {SOURCES[i - 1][1]}</div></foreignObject></svg>')
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as d:
        page, js = pathlib.Path(d, "p.html"), pathlib.Path(d, "p.js")
        page.write_text(f'<!doctype html><html lang="{LANG}"><meta charset="utf-8"><style>{CSS}</style><body>{pages}</body></html>')
        name = t("mochi_table_test", "mochi_prueba_en_la_mesa")
        js.write_text(f"""const {{chromium}}=require('playwright');(async()=>{{const b=await chromium.launch();
const p=await b.newPage({{viewport:{{width:1123,height:794}},deviceScaleFactor:1.6}});await p.goto('file://{page}');
await p.pdf({{path:'{OUT}/{name}.pdf',preferCSSPageSize:true,printBackground:true}});
const s=await p.$$('svg');for(let i=0;i<s.length;i++)await s[i].screenshot({{path:`{OUT}/{name}_${{i+1}}.png`}});await b.close()}})()""")
        subprocess.run(["node", str(js)], check=True)


if __name__ == "__main__":
    main()
