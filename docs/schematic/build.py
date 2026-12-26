"""Draws Mochi's wiring sheets: python3 docs/schematic/build.py [en|es] [out dir]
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


# ---------------------------------------------------------------- 1 power
def power():
    s = []
    # cells
    s.append(rect(40, 96, 300, 190, "#eef1f4", "#888"))
    s.append(text(190, 118, t("Battery holder, two 18650", "Portapilas, dos 18650"), 14, anchor="middle", weight=700))
    for y, l, r, n in ((150, "−", "+", 2), (225, "+", "−", 1)):
        s.append(rect(85, y - 20, 210, 40, "#cfe3f7", "#1769c2", 8) + text(190, y + 5, t(f"Cell {n}  (3.5 to 4.2 V)", f"Pila {n}  (3,5 a 4,2 V)"), 12.5,
                                                                          anchor="middle", weight=600))
        s.append(text(98, y + 6, l, 18, anchor="middle", weight=700) + text(282, y + 6, r, 18, anchor="middle", weight=700))
    s.append(wire(BAT, (85, 150), (60, 150), (60, 225), (85, 225), w=4) + dot(60, 187, BAT))
    # bms
    s.append(part(480, 96, 150, 190, "BMS 2S", t("protects the cells", "protege las pilas")))
    s.append(wire(BAT, (295, 150), (480, 150), w=4) + wire(GND, (295, 225), (400, 225), (400, 255), (480, 255), w=4))
    s.append(wire(CS, (60, 187), (20, 187), (20, 305), (440, 305), (440, 203), (480, 203), w=2.5))
    s += [pin(480, 150, "B+", color=BAT), pin(480, 203, "BM", color=CS), pin(480, 255, "B−"), pin(630, 150, "P+", "r", BAT), pin(630, 255, "P−", "r")]
    s += [tag(385, 150, t("7 to 8.4 V", "7 a 8,4 V"), BAT), tag(230, 305, t("centre, between the cells: thin wire", "centro, entre las dos pilas: cable delgado"), CS)]
    # switch, regulator
    s.append(wire(BAT, (630, 150), (690, 150), w=4) + wire(BAT, (750, 150), (820, 150), w=4) + wire(GND, (630, 255), (820, 255), w=4))
    s.append(dot(690, 150, BAT) + dot(750, 150, BAT) + '<path d="M690 150 L742 124" stroke="#222" stroke-width="4"/>')
    s.append(text(720, 108, t("Switch", "Interruptor"), 13, anchor="middle", weight=700) + text(720, 180, t("only on the +", "solo en el +"), 11, "#555", "middle"))
    s.append(part(820, 96, 150, 190, "Mini560", t("regulator, 5 V", "regulador, 5 V")))
    s += [pin(820, 150, "IN+", color=BAT), pin(820, 255, "IN− (GND)"), pin(970, 150, "OUT+", "r", V5), pin(970, 255, "OUT−", "r")]
    s += [dot(630, 150, BAT), dot(630, 255)]
    # two pairs
    s.append(wire(V5, (970, 150), (1070, 150), (1070, 392), (620, 392), w=4) + wire(GND, (970, 255), (1040, 255), (1040, 432), (620, 432), w=4))
    s.append(wire(V5, (1070, 392), (1070, 502), (620, 502), w=4) + wire(GND, (1040, 432), (1040, 542), (620, 542), w=4))
    s += [dot(970, 150, V5), dot(970, 255), dot(1070, 392, V5, 6), dot(1040, 432, GND, 6), tag(1020, 150, "5 V", V5)]
    s += [tag(845, 412, t("PAIR 1: motors, servo, sound", "PAR 1: motores, servo, sonido"), V5), tag(845, 522, t("PAIR 2: Raspberry and Pico", "PAR 2: Raspberry y Pico"), V5)]
    s.append(part(330, 352, 290, 100, t("Crickit, under the DC jack", "Crickit, debajo del enchufe redondo")))
    s += [pin(620, 392, t("+ (centre of the jack)", "+ (centro del enchufe)"), "r", V5), pin(620, 432, t("GND (outside of the jack)", "GND (parte de afuera)"), "r")]
    s.append(part(330, 462, 290, 100, t("Raspberry, from below (sheet 2)", "Raspberry, por debajo (hoja 2)")))
    s += [pin(620, 502, t("pin 2 (5 V)", "pin 2 (5 V)"), "r", V5), pin(620, 542, t("pin 6 (GND)", "pin 6 (GND)"), "r")]
    s.append(note(40, 352, 270, 200, t("How the holder is wired", "Cómo se cablea el portapilas"), [
        t("Follow the + and − marks in your holder: the drawing shows the cells facing opposite ways.",
          "Sigue las marcas + y − de tu portapilas: el dibujo muestra las pilas en sentidos contrarios."),
        t("One bridge joins the + of cell 1 to the − of cell 2.", "Un puente une el + de la pila 1 con el − de la pila 2."),
        t("Solder with <b>no cells in it</b>.", "Suelda <b>sin las pilas puestas</b>.")], BAT))
    s.append(note(40, 582, 330, 190, t("The BMS", "El BMS"), [
        t("Do not run on the cells without it: nothing else stops a short or a flat cell.", "No uses las pilas sin él: nada más corta un cortocircuito o una pila agotada."),
        t("Ask for 2S, 5 A or more, with pads B+, BM (or MB), B−, P+ and P−.", "Debe ser 2S, de 5 A o más, con B+, BM (o MB), B−, P+ y P−."),
        t("It goes flat under the holder, between the rails, wrapped in insulating tape: 45 × 34 × 5 mm free. A 47 × 23 one needs 1 mm trimmed off each block.",
          "Va plano debajo del portapilas, entre los rieles y forrado con cinta aislante: hay 45 × 34 × 5 mm. Uno de 47 × 23 pide rebajar 1 mm a cada bloque.")], BAT, 12))
    s.append(note(385, 582, 330, 190, t("Charging", "Cómo se cargan"), [
        t("Simplest: switch off, take the cells out, use a normal 18650 charger (4.2 V).", "Lo más simple: apagar, sacar las pilas y usar un cargador normal de 18650 (4,2 V)."),
        t("Without taking them out: an <b>8.4 V charger for 2S lithium</b> on P+ and P−, switch off. Never a plain 9 V or 12 V adapter.",
          "Sin sacarlas: un <b>cargador de 8,4 V para litio 2S</b> en P+ y P−, con el interruptor apagado. Nunca un adaptador común de 9 o 12 V."),
        t("Use two equal cells, charged alike.", "Usa dos pilas iguales y con la misma carga.")], DC, 12))
    s.append(note(730, 582, 350, 190, t("Thickness and care", "Grosor y cuidado"), [
        t("Battery, switch, regulator and pair 1: 20 AWG. Pair 2: 22 AWG or thicker.", "Pilas, interruptor, regulador y par 1: cable 20 AWG. Par 2: 22 AWG o más grueso."),
        t("The switch must take 5 A.", "El interruptor debe aguantar 5 A."),
        t("<b>Never plug in the Raspberry's USB-C with the switch on.</b>", "<b>Nunca conectes el USB-C de la Raspberry con el interruptor encendido.</b>"),
        t("Leave the Crickit's own switch ON.", "Deja en ON el interruptor del Crickit.")], V5, 12))
    return s


# ---------------------------------------------------------------- 2 the Pi's pins, from below
def pins():
    s = []
    x = lambda n: 959 - ((n - 1) // 2) * 42                  # seen from below: pins 1 and 2 at the right
    ye, yo = 370, 412                                        # even row (at the board's edge, up), odd row
    s.append('<path d="M24 474 V322 Q24 312 34 312 H1086 Q1096 312 1096 322 V474" fill="#e3f0e6" stroke="#2b8a3e" stroke-width="1.5"/>')
    s.append(text(40, 88, t("The Raspberry ALONE, turned over: you see the side without the ports, the pins' solder joints along the top edge",
                            "La Raspberry SOLA, volteada: ves el lado sin puertos, con las soldaduras de los pines en el borde de arriba"), 13.5, "#2b8a3e", weight=700))
    for cx in (81, 1039):
        s.append(f'<circle cx="{cx}" cy="{ye}" r="50" fill="#fff" stroke="#c33" stroke-width="2" stroke-dasharray="5 4"/><circle cx="{cx}" cy="{ye}" r="20" fill="#d9d9d9" stroke="#777"/>')
        s.append(text(cx, ye + 36, t("post", "poste"), 12, "#c33", "middle", 700))
    s.append(text(40, 460, t("← USB and network end", "← lado de los USB y la red"), 13, weight=700) + text(1080, 460, "microSD →", 13, anchor="end", weight=700))
    used = {1: V3, 3: SDA, 5: SCL, 9: GND, 17: V3, 19: DAT, 23: CLK, 29: TX, 2: V5, 4: V5, 6: GND, 14: GND, 18: RST, 20: GND, 22: DC, 24: CS, 26: CS}
    taken = {8, 10, 12, 35, 36, 40, 7}
    for n in range(1, 41):
        cx, cy = x(n), yo if n % 2 else ye
        c = used.get(n, "#fff")
        s.append(f'<circle cx="{cx}" cy="{cy}" r="16" fill="{c}" stroke="{"#c33" if n in taken else "#777"}" stroke-width="{2.5 if n in taken else 1.5}"/>')
        s.append(f'<text x="{cx}" y="{cy + 5}" text-anchor="middle" font-size="13" font-weight="700" fill="{"#fff" if n in used else "#777"}">{n}</text>')
        if n in taken:
            s.append(f'<path d="M{cx - 11} {cy - 11} L{cx + 11} {cy + 11}" stroke="#c33" stroke-width="2"/>')
    odd = [(1, 634, "3.3 V", t("distance sensor VIN", "sensor de distancia VIN")), (3, 614, "SDA (GPIO 2)", t("distance sensor SDA", "sensor de distancia SDA")),
           (5, 594, "SCL (GPIO 3)", t("distance sensor SCL", "sensor de distancia SCL")), (9, 574, "GND", t("distance sensor GND", "sensor de distancia GND")),
           (17, 554, "3.3 V", t("displays, VCC and LED", "pantallas, VCC y LED")), (19, 534, "MOSI (GPIO 10)", t("displays SDA", "pantallas SDA")),
           (23, 514, "SCLK (GPIO 11)", t("displays SCK", "pantallas SCK")), (29, 494, "RX (GPIO 5)", "Pico GP0 (pin 1)")]
    even = [(2, 116, "5 V", t("regulator OUT+, pair 2", "regulador OUT+, par 2")), (4, 137, "5 V", "Pico VSYS (pin 39)"),
            (6, 158, "GND", t("regulator OUT−, pair 2", "regulador OUT−, par 2")), (14, 179, "GND", "Pico GND (pin 38)"),
            (18, 200, "GPIO 24", t("displays RESET", "pantallas RESET")), (20, 221, "GND", t("displays GND", "pantallas GND")),
            (22, 242, "GPIO 25", t("displays A0/DC", "pantallas A0/DC")), (24, 263, "CE0 (GPIO 8)", t("left eye CS", "ojo izquierdo CS")),
            (26, 284, "CE1 (GPIO 7)", t("right eye CS", "ojo derecho CS"))]
    for n, y, a, b in odd + even:
        cx, c = x(n), used[n]
        s.insert(1, wire(c, (cx, yo + 16 if n % 2 else ye - 16), (cx, y), (cx - 14, y), w=2.5))
        s.append(text(cx - 20, y + 4, f'<tspan font-weight="700" fill="{c}">{n} · {a}</tspan> → {b}', 12.5, anchor="end"))
    s.append(note(40, 654, 345, 140, t("Find each pin with the meter", "Ubica cada pin con el multímetro"), [
        t("Nothing powered, Crickit off. On continuity, touch the pin's tip on the chip side and its joint below: the right one beeps.",
          "Todo apagado y sin el Crickit. En continuidad, toca la punta del pin por el lado del chip y su soldadura por debajo: pita la correcta."),
        t("2 beeps with 4; 1 with 17; 6 with 9, 14, 20, 25, 30, 34 and 39.", "El 2 pita con el 4; el 1 con el 17; el 6 con 9, 14, 20, 25, 30, 34 y 39.")], V5, 12))
    s.append(note(395, 654, 345, 140, t("How to solder and route", "Cómo soldar y por dónde van"), [
        t("Wires lie flat, 25 cm long, and leave by the lower edge, beside the servo. Keep them off the four posts and the microSD.",
          "Cables acostados, de 25 cm, que salen por el borde de abajo, al lado del servo. Lejos de los cuatro postes y de la microSD."),
        t("Tape over the joints. 30 AWG for signals, 22 AWG for 2 and 6.", "Cinta aislante sobre las soldaduras. 30 AWG para señales, 22 AWG para el 2 y el 6."),
        t("<b>Nothing goes in the Crickit's 40 holes.</b>", "<b>En los 40 agujeros del Crickit no va nada.</b>")], DC, 12))
    s.append(note(750, 654, 335, 140, t("Careful", "Cuidado"), [
        t("Only 2 and 4 carry 5 V. A solder bridge to a neighbour kills the Raspberry.", "Solo el 2 y el 4 llevan 5 V. Un puente con un vecino daña la Raspberry."),
        t("Leave the crossed ones: the Crickit uses 8, 10, 12, 35, 36 and 40, and 7 is part of the Pico's serial port.",
          "No uses los tachados: 8, 10, 12, 35, 36 y 40 son del Crickit, y el 7 es parte del puerto serie de la Pico."),
        t("3 and 5 are shared with the Crickit; that is correct (I2C).", "El 3 y el 5 se comparten con el Crickit; es correcto (I2C).")], "#c33", 12))
    return s


# ---------------------------------------------------------------- 3 displays and camera
def displays():
    s = [part(60, 90, 220, 400, t("Raspberry pins", "Pines de la Raspberry"), t("from below, sheet 2", "por debajo, hoja 2"), "#e9f3ea"),
         part(440, 90, 220, 400, t("LEFT eye", "Ojo IZQUIERDO"), t("Mochi's own left", "la izquierda de Mochi")),
         part(840, 90, 220, 400, t("RIGHT eye", "Ojo DERECHO"), t("Mochi's own right", "la derecha de Mochi"))]
    rows = [("VCC", "17 · 3.3 V", V3), ("GND", "20 · GND", GND), ("CS", "24 · GPIO 8", CS), ("RESET", "18 · GPIO 24", RST), ("A0/DC", "22 · GPIO 25", DC),
            ("SDA", "19 · GPIO 10", DAT), ("SCK", "23 · GPIO 11", CLK), ("LED", "", V3)]
    for i, (n, h, c) in enumerate(rows):
        y = 150 + i * 40
        if h:
            s.append(wire(c, (280, y), (440, y)) + pin(280, y, h, "r", c))
            if n != "CS":
                s.append(wire(c, (660, y), (840, y)) + pin(660, y, n, "r", c))
        s += [pin(440, y, n, color=c), pin(840, y, n, color=c)]
    y = 150 + 2 * 40
    s.append(wire(CS, (280, 470), (750, 470), (750, y), (840, y)) + pin(280, 470, "26 · GPIO 7", "r", CS) + dot(840, y, CS))
    s[1] = part(440, 90, 220, 360, t("LEFT eye", "Ojo IZQUIERDO"), t("Mochi's own left", "la izquierda de Mochi"))
    s[2] = part(840, 90, 220, 360, t("RIGHT eye", "Ojo DERECHO"), t("Mochi's own right", "la derecha de Mochi"))
    for x0 in (440, 840):                                     # LED joined to VCC on each board
        s.append(wire(V3, (x0, 150), (x0 - 28, 150), (x0 - 28, 430), (x0, 430), w=2.5) + dot(x0 - 28, 150, V3) + dot(x0, 430, V3) + dot(x0, 150, V3))
    s.append(text(360, 140, "3.3 V", 12, V3, "middle", 700))
    s.append(text(750, 505, t("the right eye's CS has a wire of its own", "el CS del ojo derecho lleva su propio cable"), 12, CS, "middle", 700))
    s.append(note(40, 530, 340, 235, t("How to wire them", "Cómo cablearlas"), [
        t("From each pin one wire goes to the left eye, and another carries on from there to the right eye.",
          "De cada pin de la Raspberry sale un cable al ojo izquierdo, y del ojo izquierdo sigue otro al ojo derecho."),
        t("Except CS: each eye has its own.", "Menos CS: cada ojo tiene el suyo."),
        t("LED is joined to VCC on the board itself.", "LED se une con VCC en la misma placa."),
        t("TF-CS, TF-MOSI, TF-MISO, TF-SCK and TF-CD stay empty: they are for the memory card.", "TF-CS, TF-MOSI, TF-MISO, TF-SCK y TF-CD quedan vacíos: son de la tarjeta de memoria."),
        t("Pins cut to 4.5 mm: they face up in the head.", "Pines cortados a 4,5 mm: en la cabeza quedan hacia arriba.")], CS))
    s.append(note(395, 530, 330, 235, t("Camera: no soldering", "Cámara: no se suelda"), [
        t("Its ribbon goes to the Raspberry's connector marked CAMERA, not DISPLAY.", "Su cinta va al conector CAMERA de la Raspberry, no a DISPLAY."),
        t("Its metal contacts face <b>away from the flap</b> of the connector, the plastic piece you lift.", "Sus contactos de metal miran <b>al lado contrario de la pestaña</b> del conector, la pieza de plástico que se levanta."),
        t("If the camera came with its ribbon on, leave that end as it is.", "Si la cámara vino con la cinta puesta, no toques ese extremo."),
        t("Power off while you plug it.", "Conéctala con todo apagado.")], DC))
    s.append(f'<foreignObject x="740" y="530" width="340" height="235"><div xmlns="http://www.w3.org/1999/xhtml" class="note" style="border-color:#444;font-size:12.5px">'
             f'<b>{t("Lines for /boot/firmware/config.txt", "Líneas para /boot/firmware/config.txt")}</b><pre>dtparam=spi=on\ndtparam=i2c_arm=on\ncamera_auto_detect=1\ndtoverlay=uart3\ndtoverlay=max98357a,sdmode-pin=16</pre>'
             + t("The last one needs <b>sdmode-pin=16</b>. Without it the sound driver takes GPIO 4, which the Pico's serial port also uses.",
                 "La última necesita <b>sdmode-pin=16</b>. Sin eso, el sonido toma el GPIO 4, que también usa la línea serie del Pico.") + "</div></foreignObject>")
    return s


# ---------------------------------------------------------------- 4 Pico and microphone
def pico():
    s = []
    px, py, w = 440, 100, 200
    s.append(rect(px, py, w, 560, "#dff1e4", "#2b8a3e", 8) + rect(px + 70, py - 14, 60, 34, "#ccc") + text(px + w / 2, py + 7, "USB", 12, anchor="middle", weight=700))
    s.append(text(px + w / 2, 470, "Raspberry Pi", 15, anchor="middle", weight=700) + text(px + w / 2, 490, "Pico", 15, anchor="middle", weight=700))
    s.append(text(px + w / 2, 516, t("seen from above", "vista desde arriba"), 12, "#555", "middle") + text(px + w / 2, 532, t("(the side with the chip)", "(el lado del chip)"), 12, "#555", "middle"))
    use = {1: ("GP0", TX), 31: ("GP26", SIG), 33: ("AGND", GND), 36: ("3V3 OUT", V3), 38: ("GND", GND), 39: ("VSYS", V5)}
    pos = {}
    for n in range(1, 41):
        i = n - 1 if n <= 20 else 40 - n
        x, y = (px if n <= 20 else px + w), py + 40 + i * 26.5
        pos[n] = (x, y)
        c = use.get(n, ("", "#bbb"))[1]
        s.append(dot(x, y, c, 7 if n in use else 5))
        inside = f"{n} · {use[n][0]}" if n in use else str(n)
        s.append(text(x + (13 if n <= 20 else -13), y + 4, inside, 12.5 if n in use else 10, c if n in use else "#999", "start" if n <= 20 else "end", 700 if n in use else 400))
    s.append(part(40, 88, 250, 202, t("Raspberry pins (sheet 2)", "Pines de la Raspberry (hoja 2)"), fill="#e9f3ea"))
    s += [pin(290, pos[1][1], t("29 · GPIO 5 (RX)", "29 · GPIO 5 (RX)"), "r", TX)]
    s.append(wire(TX, (290, pos[1][1]), pos[1]) + dot(*pos[1], TX, 7) + dot(290, pos[1][1], TX))
    s.append(text(396, pos[1][1] - 10, t("sound", "sonido"), 12, TX, "middle", 700))
    s += [pin(290, 200, "4 · 5 V", "r", V5), pin(290, 250, "14 · GND", "r")]
    x39, y39 = pos[39]; x38, y38 = pos[38]
    s.append(wire(V5, (290, 200), (330, 200), (330, 62), (720, 62), (720, y39), (x39, y39)) + dot(x39, y39, V5, 7) + dot(290, 200, V5))
    s.append(wire(GND, (290, 250), (350, 250), (350, 76), (700, 76), (700, y38), (x38, y38)) + dot(x38, y38, GND, 7) + dot(290, 250))
    s.append(tag(400, 62, "5 V", V5))
    s.append(part(840, 175, 220, 250, "MAX9814", t("microphone", "micrófono")))
    for n, y, nm, c in ((36, 235, "VDD", V3), (33, 285, "GND", GND), (31, 335, "OUT", SIG)):
        xx = {36: 800, 33: 780, 31: 760}[n]
        s.append(wire(c, pos[n], (xx, pos[n][1]), (xx, y), (840, y)) + dot(*pos[n], c, 7) + pin(840, y, nm, color=c))
    s += [text(852, 372, t("GAIN: empty", "GAIN: vacío"), 12, "#777"), text(852, 394, t("A/R (or AR): empty", "A/R (o AR): vacío"), 12, "#777"),
          text(852, 414, t("Follow the labels, not this order", "Guíate por las etiquetas, no por el orden"), 10.5, "#c33")]
    s.append(note(40, 320, 350, 250, t("Careful: the Pico goes in with its pins down", "Ojo: la Pico va con los pines hacia abajo"), [
        t("You solder to the pins from below, where left and right are <b>swapped</b>. Mark pin 1 (beside the USB) before you start.",
          "Se suelda a los pines por debajo, y ahí izquierda y derecha quedan <b>al revés</b>. Marca el pin 1 (junto al USB) antes de empezar."),
        t("Solder close to the black plastic, cover with heat-shrink and cut the pin just past the joint: the Crickit is 1 mm away.",
          "Suelda pegado al plástico negro, cubre con termoencogible y corta el pin justo después: el Crickit queda a 1 mm."),
        t("Insulating tape on the Crickit's top edge.", "Cinta aislante en el borde de arriba del Crickit.")], V5))
    s.append(note(700, 460, 380, 175, t("Before it goes in the head", "Antes de meterla en la cabeza"), [
        t("Load MicroPython and firmware/mic_pico/main.py through its USB.", "Cárgale MicroPython y firmware/mic_pico/main.py por su USB."),
        t("<b>USB or Mochi's 5 V, never both.</b> Unsolder nothing: just switch Mochi off.", "<b>USB o los 5 V de Mochi, nunca los dos.</b> Basta con tener Mochi apagado."),
        t("The microphone runs on the Pico's 3.3 V, so its signal cannot pass 3.3 V.", "El micrófono usa los 3,3 V de la Pico, así que su señal no pasa de 3,3 V.")], TX))
    s.append(note(40, 590, 350, 170, t("Why pin 29", "Por qué el pin 29"), [
        t("It is the input of the Raspberry's third serial port. The usual one (8 and 10) belongs to the Crickit.",
          "Es la entrada del tercer puerto serie de la Raspberry. El habitual (8 y 10) lo ocupa el Crickit."),
        t("The Pico only talks, so one data wire is enough.", "La Pico solo envía, así que basta un cable de datos.")], DC))
    return s


# ---------------------------------------------------------------- 5 Crickit terminals and sensors
def terminals():
    s = [rect(330, 84, 170, 470, "#e9f3ea", "#2b8a3e", 8), text(415, 106, "CRICKIT", 15, "#2b8a3e", "middle", 700)]
    # motors
    for k, (y, nm, m) in enumerate(((140, "MOTOR 1", t("LEFT motor", "Motor IZQUIERDO")), (200, "MOTOR 2", t("RIGHT motor", "Motor DERECHO")))):
        s.append(part(40, y - 18, 180, 52, m, "N20"))
        for dy in (-6, 18):
            s.append(wire(MOT, (220, y + dy), (330, y + dy)) + dot(220, y + dy, MOT) + dot(330, y + dy, MOT))
        s.append(text(342, y + 10, nm, 12.5, weight=700))
    s.append(text(275, 250, t("GND in the middle: empty", "GND del medio: vacío"), 9.5, "#777", "middle"))
    # servo
    s.append(part(40, 268, 180, 100, t("Head servo", "Servo de la cabeza"), "TS90A"))
    for y, n, c, cn in ((312, "SIGNAL", "#e0a000", t("orange", "naranja")), (332, "5V", V5, t("red", "rojo")), (352, "GND", "#7a4a20", t("brown", "café"))):
        s.append(wire(c, (220, y), (330, y)) + pin(220, y, cn, "r", c) + pin(330, y, ("SERVO 1  " if n == "SIGNAL" else "") + n, color=c))
    # speaker
    s.append(part(40, 390, 180, 66, t("Speaker", "Parlante"), "8 Ω 0.5 W"))
    for y, n in ((418, "SPEAKER +"), (442, "SPEAKER −")):
        s.append(wire(SPK, (220, y), (330, y)) + dot(220, y, SPK) + pin(330, y, n, color=SPK))
    # VL53
    s.append(part(40, 476, 180, 100, t("Distance", "Distancia"), "VL53L0X"))
    for i, (n, h, c) in enumerate((("VIN", "1", V3), ("GND", "9", GND), ("SDA", "3", SDA), ("SCL", "5", SCL))):
        y = 518 + i * 16
        xx = 455 - i * 45
        s.append(wire(c, (220, y), (xx, y), (xx, 584), w=2.5) + pin(220, y, n, "r", c, 11))
    s.append(rect(296, 584, 204, 44, "#e9f3ea", "#2b8a3e"))
    for i, (h, c) in enumerate((("1", V3), ("9", GND), ("3", SDA), ("5", SCL))):
        s.append(dot(455 - i * 45, 584, c) + text(455 - i * 45, 604, h, 13, c, "middle", 700))
    s.append(text(398, 621, t("Raspberry pins (sheet 2)", "pines de la Raspberry (hoja 2)"), 11, "#2b8a3e", "middle", 700))
    s[0] = rect(330, 84, 170, 390, "#e9f3ea", "#2b8a3e", 8)
    # TCRT circuit, twice
    s.append(text(810, 76, t("Edge sensors: build this circuit twice (bare TCRT5000)", "Sensores de borde: arma este circuito dos veces (TCRT5000 suelto)"), 14, anchor="middle", weight=700))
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
        t("Solder the resistors beside each sensor: only 4 wires go up to the head.", "Suelda las resistencias junto a cada sensor: así suben solo 4 cables a la cabeza.")], SIG, 12))
    s.append(note(40, 640, 510, 128, t("Terminals", "Borneras"), [
        t("If a wheel turns the wrong way, swap that motor's two wires. Nothing breaks.", "Si una rueda gira al revés, intercambia los dos cables de ese motor. No se daña nada."),
        t("The speaker has no polarity. Neither of its wires goes to GND.", "El parlante no tiene polaridad. Ninguno de sus cables va a GND."),
        t("Go by what is printed on the Crickit. SIGNAL has sockets: solder those wires to male pins.", "Guíate por lo impreso en el Crickit. SIGNAL trae huecos: suelda esos cables a pines macho.")], MOT, 12))
    s.append(note(565, 640, 525, 128, t("Left empty", "Quedan vacíos"), [
        t("Crickit: DRIVE, NEOPIXEL, CAP TOUCH, SERVO 2 to 4, SIGNAL 3 to 8 and its USB.", "Crickit: DRIVE, NEOPIXEL, CAP TOUCH, SERVO 2 a 4, SIGNAL 3 a 8 y su USB."),
        t("Distance sensor: XSHUT and GPIO1.", "Sensor de distancia: XSHUT y GPIO1."),
        t("Raspberry: USB-C, HDMI, audio, USB and network. It is set up over Wi-Fi.", "Raspberry: USB-C, HDMI, audio, USB y red. Se configura por Wi-Fi.")], "#777", 12))
    return s


# ---------------------------------------------------------------- 6 order and checks
def order():
    steps = [
        t("<b>Prepare.</b> Write the microSD with Wi-Fi and SSH on, and load the Pico's program by USB. Cells out of the robot.",
          "<b>Prepara.</b> Graba la microSD con Wi-Fi y SSH activados, y carga el programa de la Pico por USB. Las pilas, fuera del robot."),
        t("<b>Boards apart.</b> Crickit: pair 1 to the solder tails of the DC jack, below the board. Raspberry, card out: the 17 wires of sheet 2, from below. Label them.",
          "<b>Placas separadas.</b> Crickit: el par 1 a las patas del enchufe redondo, por debajo de la placa. Raspberry, sin la microSD: los 17 cables de la hoja 2, por debajo. Ponles etiqueta."),
        t("<b>Check A.</b> Then the displays (sheet 3).", "<b>Prueba A.</b> Después, las pantallas (hoja 3)."),
        t("<b>Microphone to Pico</b>, then Pico to the Raspberry's wires (sheet 4).", "<b>Micrófono a la Pico</b> y después la Pico a los cables de la Raspberry (hoja 4)."),
        t("<b>In the base:</b> motor wires, edge sensors with their resistors, distance sensor.", "<b>En la base:</b> cables de los motores, sensores de borde con sus resistencias y sensor de distancia."),
        t("<b>Power:</b> holder, BMS, switch, regulator (sheet 1). Put the cells in and do <b>checks B and C</b> with nothing on the regulator's output. <b>No BMS yet: skip this step.</b>",
          "<b>Alimentación:</b> portapilas, BMS, interruptor, regulador (hoja 1). Pon las pilas y haz las <b>pruebas B y C</b> sin nada en la salida del regulador. <b>Sin BMS todavía: sáltate este paso.</b>"),
        t("<b>Everything on the table.</b> Switch off, join both 5 V pairs, repeat check A, then <b>check D</b>. Try displays, sound, servo and motors one by one. <b>No BMS yet:</b> a 5 V adapter in the Crickit's jack and the Raspberry on its USB-C, with pairs 1 and 2 loose, their ends insulated.",
          "<b>Todo sobre la mesa.</b> Apaga, une los dos pares de 5 V, repite la prueba A y haz la <b>prueba D</b>. Prueba pantallas, sonido, servo y motores de a uno. <b>Sin BMS todavía:</b> adaptador de 5 V en el enchufe redondo del Crickit y la Raspberry por su USB-C, con los pares 1 y 2 sueltos y sus puntas aisladas."),
        t("<b>Only then into the head:</b> the Raspberry on its four posts with M2.5 x 6, chips towards the face, its wires coming out below; the ribbon through the Crickit's slot; then the Crickit pressed on. 16 wires go up through the 12 mm hole: 4 of 5 V and GND, 4 of motors, 4 of edge sensors, 4 of the distance sensor. Join them in the open head, staggered and under heat-shrink.",
          "<b>Solo entonces, a la cabeza:</b> la Raspberry en sus cuatro postes con M2.5 x 6, con los chips hacia la cara y sus cables saliendo por abajo; la cinta por la ranura del Crickit; y después el Crickit a presión. Por el hueco de 12 mm suben 16 cables: 4 de 5 V y GND, 4 de motores, 4 de los sensores de borde y 4 del de distancia. Únelos con la cabeza abierta, con las uniones escalonadas y termoencogible.")]
    checks = [
        ("A", t("No shorts, all off", "Sin cortos, todo apagado"), t("Continuity: Raspberry pin 2 with 6, 1 with 6, and 2 with 1", "Continuidad en la Raspberry: pin 2 con 6, 1 con 6 y 2 con 1"), t("no steady beep", "no pita de forma continua")),
        ("B", t("After the BMS", "Después del BMS"), t("Voltage between P+ and P−", "Voltaje entre P+ y P−"), t("7 to 8.4 V", "7 a 8,4 V")),
        ("C", t("Regulator, nothing connected", "Regulador, sin nada conectado"), t("Voltage between OUT+ and OUT−", "Voltaje entre OUT+ y OUT−"), t("4.9 to 5.2 V", "4,9 a 5,2 V")),
        ("D", t("All connected, switched on", "Todo conectado y encendido"), t("Pin 2 with 6, then 1 with 6", "Pin 2 con 6 y luego 1 con 6"), t("about 5 V, then 3.3 V", "unos 5 V y luego 3,3 V"))]
    labels = [
        ("BMS", t("2S, 5 A or more; B+, BM or MB, B−, P+, P−", "2S, 5 A o más; B+, BM o MB, B−, P+, P−")),
        ("Mini560", t("which end says IN and which OUT; 5 V version", "qué lado dice IN y cuál OUT; versión de 5 V")),
        ("VL53L0X", t("VIN (or VCC), GND, SDA, SCL", "VIN (o VCC), GND, SDA, SCL")),
        ("TCRT5000", t("bare (4 legs) or module (VCC, GND, DO, AO)", "suelto (4 patas) o módulo (VCC, GND, DO, AO)")),
        ("MAX9814", t("VDD, GND, OUT", "VDD, GND, OUT")),
        (t("Switch", "Interruptor"), t("5 A or more; the two legs that beep only when on", "5 A o más; las dos patas que pitan solo encendido"))]
    li = "".join(f"<li>{x}</li>" for x in steps)
    ck = "".join(f"<tr><td class='k'>{a}</td><td>{b}</td><td>{c}</td><td><b>{d}</b></td></tr>" for a, b, c, d in checks)
    lb = "".join(f"<tr><td><b>{a}</b></td><td>{b}</td></tr>" for a, b in labels)
    return [f'<foreignObject x="40" y="70" width="500" height="700"><div xmlns="http://www.w3.org/1999/xhtml" class="col"><h2>{t("Order", "Orden")}</h2><ol>{li}</ol></div></foreignObject>',
            f'<foreignObject x="565" y="70" width="515" height="700"><div xmlns="http://www.w3.org/1999/xhtml" class="col"><h2>{t("Checks with the multimeter", "Pruebas con el multímetro")}</h2>'
            f'<table>{ck}</table><p>{t("If a result differs, switch off and stop there. A new BMS may give 0 V until it is charged for a moment.", "Si algo no da, apaga y no sigas. Un BMS nuevo puede dar 0 V hasta que se carga un momento.")}</p>'
            f'<h2>{t("Confirm on your boards before soldering", "Confirma en tus placas antes de soldar")}</h2><table>{lb}</table>'
            f'<p>{t("If a label is different from the sheet, stop and ask: the label on the board wins.", "Si una etiqueta no coincide con la hoja, no sueldes y pregúntame: manda lo que diga la placa.")}</p></div></foreignObject>']


SHEETS = [(power, t("Power: from the cells to 5 V", "Alimentación: de las pilas a los 5 V")),
          (pins, t("The Raspberry's pins, soldered from below", "Los pines de la Raspberry, soldados por debajo")),
          (displays, t("Displays and camera", "Pantallas y cámara")),
          (pico, t("Pico and microphone", "Pico y micrófono")),
          (terminals, t("Motors, servo, speaker and sensors", "Motores, servo, parlante y sensores")),
          (order, t("Soldering order and checks", "Orden de soldadura y pruebas"))]
CONFIRM = t("No maker's document, confirm on the board", "Sin documento del fabricante, confirma en tu placa")
RPI = "raspberrypi.com/documentation (GPIO)"
SCHEM = t("Adafruit's schematic and guide of the Crickit HAT (learn.adafruit.com)", "esquema y guía de Adafruit del Crickit HAT (learn.adafruit.com)")
SOURCES = [
    (f"{SCHEM}; {RPI}", t("the BMS and the Mini560 (names and limits come from sellers' sheets), the switch and the battery holder.",
                          "el BMS y el Mini560 (nombres y límites salen de fichas de vendedores), el interruptor y el portapilas.")),
    (f"{RPI}; {t('Raspberry Pi 4 datasheet (serial port 3)', 'ficha de la Raspberry Pi 4 (puerto serie 3)')}; {SCHEM}",
     t("nothing here. The room behind the board comes from Mochi's CAD model, not tried yet.", "nada aquí. El espacio detrás de la placa sale del modelo de Mochi; falta probarlo.")),
    (f"{RPI}; raspberrypi.com {t('camera guide', 'guía de la cámara')}; {t('firmware overlays README', 'README de overlays del firmware')}; {t('GC9A01A datasheet (3.3 V)', 'ficha del GC9A01A (3,3 V)')}",
     t("the display boards. Follow the names printed beside their pins.", "las placas de las pantallas. Guíate por los nombres impresos junto a sus pines.")),
    (t("Raspberry Pi Pico pinout and datasheet; MAX9814 datasheet (Analog Devices); ", "plano de pines y ficha de la Raspberry Pi Pico; ficha del MAX9814 (Analog Devices); ") + RPI,
     t("your microphone board: VDD, GND and OUT.", "tu placa del micrófono: VDD, GND y OUT.")),
    (f"{SCHEM}; {t('TCRT5000 datasheet (Vishay); VL53L0X datasheet (ST)', 'ficha del TCRT5000 (Vishay); ficha del VL53L0X (ST)')}; {RPI}",
     t("the servo's colours, the distance sensor's board and any TCRT5000 module.", "los colores del servo, la placa del sensor de distancia y los módulos TCRT5000.")),
    (t("the ones on sheets 1 to 5", "las de las hojas 1 a 5"), t("the list at the right. Nothing has been tried on the robot yet.", "la lista de la derecha. Nada se ha probado todavía en el robot."))]
CSS = """@page{size:297mm 210mm;margin:0}*{box-sizing:border-box}body{margin:0;font-family:Inter,'DejaVu Sans',Arial,sans-serif}
svg{display:block;width:297mm;height:210mm;page-break-after:always;font-family:inherit}svg:last-child{page-break-after:auto}
.note{border-left:4px solid;padding:2px 8px;line-height:1.32}.note ul{margin:3px 0 0;padding-left:15px}.note li{margin-bottom:3px}
pre{font:600 13px 'JetBrains Mono','DejaVu Sans Mono',monospace;background:#f1f3f5;padding:8px;margin:6px 0}
.src{font-size:11px;line-height:1.4;color:#444;border-top:1px solid #ccc;padding-top:3px}
.col h2{font-size:17px;margin:4px 0 8px}.col li{margin-bottom:11px;padding-left:4px}.col{font-size:14px;line-height:1.38}.col ol{padding-left:22px;margin:0}
table{border-collapse:collapse;width:100%;font-size:13px}td{border-bottom:1px solid #ccc;padding:7px 6px;vertical-align:top}.k{font-weight:800;color:#d62828;font-size:16px}"""


def main():
    pages = ""
    for i, (f, title) in enumerate(SHEETS, 1):
        pages += (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}"><rect width="{W}" height="{H}" fill="#fff"/>' + text(40, 42, f"{i}. {title}", 22, weight=800)
                  + text(W - 40, 42, f"Mochi · {t('wiring', 'conexiones')} · 2026-12-26 · {i}/{len(SHEETS)}", 12, "#777", "end") + "".join(f())
                  + f'<foreignObject x="40" y="796" width="1040" height="38"><div xmlns="http://www.w3.org/1999/xhtml" class="src"><b>{t("Sources", "Fuentes")}:</b> {SOURCES[i - 1][0]}.<br/>'
                  + f'<b style="color:#c33">{CONFIRM}:</b> {SOURCES[i - 1][1]}</div></foreignObject></svg>')
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as d:
        page, js = pathlib.Path(d, "p.html"), pathlib.Path(d, "p.js")
        page.write_text(f'<!doctype html><html lang="{LANG}"><meta charset="utf-8"><style>{CSS}</style><body>{pages}</body></html>')
        name = t("mochi_wiring", "mochi_esquematico")
        js.write_text(f"""const {{chromium}}=require('playwright');(async()=>{{const b=await chromium.launch();
const p=await b.newPage({{viewport:{{width:1123,height:794}},deviceScaleFactor:1.6}});await p.goto('file://{page}');
await p.pdf({{path:'{OUT}/{name}.pdf',preferCSSPageSize:true,printBackground:true}});
const s=await p.$$('svg');for(let i=0;i<s.length;i++)await s[i].screenshot({{path:`{OUT}/{name}_${{i+1}}.png`}});await b.close()}})()""")
        subprocess.run(["node", str(js)], check=True)


if __name__ == "__main__":
    main()
