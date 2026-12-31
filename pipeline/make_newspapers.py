"""Set and print the hideout's newspapers: two double pages and a front page, yellowed and creased."""

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).parent))
from make_ruin_textures import aged, blend, field, rgb, save

PRESS = Path(__file__).parent.parent / "assets" / "press"
SUPPLEMENTAL = "/System/Library/Fonts/Supplemental/"
FACES = {"text": "Times New Roman.ttf", "bold": "Times New Roman Bold.ttf", "italic": "Times New Roman Italic.ttf", "sans": "Arial Narrow Bold.ttf", "poster": "DIN Condensed Bold.ttf"}
WIDE, TALL, FINE = 1024, 1588, 3
"""A page in finished pixels, and how much larger it is set."""
MARGIN, GUTTER, COLUMNS = 40, 13, 6
COLUMN = (WIDE - 2 * MARGIN - (COLUMNS - 1) * GUTTER) / COLUMNS
INK, GREY = 22, 95

STORIES = {
    "indoors": "Householders across the county were told last night to lock their doors, draw their curtains and remain inside until further notice. The order, read on every wireless station shortly after nine, applies to all persons without exception. Windows at street level should be covered. Lights should not be shown after dark. Residents are asked not to answer the door to any caller, including persons known to them, who cannot give their name when asked. A spokesman for the Home Department said the measure was a precaution and that there was no cause for alarm. He declined to say how many districts had stopped answering the telephone. Police stations in the northern suburbs were found unattended on Tuesday morning. Shops may open between ten and noon while stocks last. Water should be drawn and stored now, in any clean vessel, and boiled for ten minutes before use.",
    "fever": "The Chief Medical Officer repeated yesterday that the illness is only a fever and that most patients can be nursed at home. Doctors at three hospitals disagree. In a letter seen by this newspaper they describe patients who became quiet on the third day, were certified dead, and were later found standing. The letter asks that wards be locked from the outside. The Ministry said it did not comment on private correspondence. Relatives waiting at the gates of the General Infirmary were moved on by soldiers shortly before dusk. Several said they had heard knocking from within the building. Anyone who has been bitten or scratched should report at once to the nearest dressing station and should not travel by bus or train.",
    "hospitals": "The last four hospitals still admitting patients closed their doors at midnight. Nurses at St Bride's chained the main entrance themselves after a night in which, one of them said, nobody who came in went out again. Ambulances have been withdrawn. The sick should be kept in a separate room with the door secured and the window covered, and should not be approached once they have stopped speaking. Families who are unable to follow this advice may telephone the number printed below, although callers yesterday reported that it rang without reply. Supplies of morphine, dressings and disinfectant have been moved by road to an address which the authorities will not disclose.",
    "bridge": "Troops continued to hold the river bridge last night against what an officer described as a very large crowd which would not disperse. Firing was heard from the east bank until three in the morning. The crossing is closed to civilians in both directions. Engineers have placed charges on the centre span and will use them if ordered. Men of the Second Battalion, some of whom have not slept since Sunday, said that the crowd made no sound and did not stop when told to. A major who asked not to be named said that they were counting on daylight. The low road by the gasworks is under water and should not be attempted on foot.",
    "trains": "The final passenger services will leave the Central Station tonight at 7.15, 8.40 and 10.05. No further trains will run. Only persons holding a stamped pass will be allowed on to the platforms, and each may carry one bag. The railway cannot say where the trains will stop, only that they will go north for as long as the line is clear. Crowds began to gather before dawn yesterday and by noon had filled the square as far as the cathedral steps. Those without passes are asked to go home and to stay there. Drivers have been instructed not to slow down at any station on the way.",
    "curfew": "A curfew will be in force from six in the evening until eight in the morning. Anyone seen on the streets between those hours will be presumed to be ill and dealt with accordingly. Church bells will not be rung. Dogs should be kept indoors and quiet. Motorists must not sound their horns, and the council has disconnected the clock on the Corn Exchange. It is now understood that noise draws them.",
    "food": "Bakers in the lower town sold out within the hour. The council will issue tinned goods from the drill hall on Friday if the roads allow. One parcel will be given to each household on production of a ration card. Queues must be kept silent. Potatoes, flour and bottled gas are not expected again this month, and shoppers are advised to share with neighbours who can still be heard.",
    "radio": "Listeners should keep a set tuned to the emergency wavelength, where a bulletin is read at six, noon and six. If the bulletin is not read, listeners should assume that the advice given in the previous one still applies. Batteries should be spared. Three northern transmitters have been silent since Monday and engineers sent to repair them have not returned.",
    "leader": "It is not the habit of this newspaper to frighten its readers. We have printed through two wars and a flood and have missed no edition. Tonight our presses are being run by nine people, of whom two have never done the work before. We shall print tomorrow if we are able. If we are not, we ask those who read this to be patient with one another, to keep their doors shut, and to remember that this has a beginning and must therefore have an end.",
    "missing": "ARTHUR PELL, 61, grey coat, last seen Mill Lane. MRS D. HOLLIS, blue scarf, left home Sunday to find her sister. JOHN AND EDITH MARSH, travelling from the coast by car. THOMAS REEVE, railwayman, tall, walks with a stick. MISS A. LOWE, nurse, St Bride's. HENRY CROFT, wearing pyjamas. Any news to this office. If he does not know his name do not let him in.",
}


def fetched_face(kind, size):
    path = PRESS / "masthead.ttf" if kind == "masthead" else SUPPLEMENTAL + FACES[kind]
    return ImageFont.truetype(str(path), round(size * FINE))


class Page:
    """Measures are in finished pixels, from the top left."""

    def __init__(self):
        self.sheet = Image.new("L", (WIDE * FINE, TALL * FINE), 255)
        self.pen = ImageDraw.Draw(self.sheet)

    def left(self, column):
        return MARGIN + column * (COLUMN + GUTTER)

    def span(self, columns):
        return columns * COLUMN + (columns - 1) * GUTTER

    def write(self, x, y, words, kind, size, shade=INK, anchor="la"):
        self.pen.text((x * FINE, y * FINE), words, font=fetched_face(kind, size), fill=shade, anchor=anchor)

    def rule(self, x0, y0, x1, y1, weight=1.0, shade=INK):
        self.pen.line([(x0 * FINE, y0 * FINE), (x1 * FINE, y1 * FINE)], fill=shade, width=max(1, round(weight * FINE)))

    def headline(self, x, y, width, lines, tall, kind="bold", squeeze=0.86):
        """Each line fills the measure, narrowed the way display type is; returns where it ends."""
        for words in lines:
            face = fetched_face(kind, tall)
            x0, y0, x1, y1 = face.getbbox(words)
            block = Image.new("L", (x1 - x0, y1 - y0), 255)
            ImageDraw.Draw(block).text((-x0, -y0), words, font=face, fill=INK)
            size = min(width * FINE, block.width * squeeze)
            self.sheet.paste(block.resize((round(size), block.height), Image.LANCZOS), (round(x * FINE + (width * FINE - size) / 2), round(y * FINE)))
            y += block.height / FINE + tall * 0.17
        return y

    def centred(self, x, y, width, words, kind, size):
        self.write(x + width / 2, y, words, kind, size, anchor="ma")
        return y + size * 1.25

    def text(self, story, columns, top, bottom, size=11.2, start=0, drop=True):
        """Justified columns; the story comes round again if there is room left."""
        face, words, lead = fetched_face("text", size), STORIES[story].split(), size * 1.12
        k, space = start, face.getlength(" ")
        while k and not words[k - 1].endswith("."):
            k += 1
        for number, column in enumerate(columns):
            x, y, first = self.left(column), top, number == 0
            indent, held = 0, 0
            if first and drop:
                initial = words[k][0]
                big = fetched_face("bold", lead * 3.35)
                self.pen.text((x * FINE, (y + lead * 2.82) * FINE), initial, font=big, fill=INK, anchor="ls")
                indent, held = big.getlength(initial) + 3 * FINE, 3
            opening = first and drop
            while y + lead < bottom:
                room = COLUMN * FINE - (indent if held > 0 else 0)
                line, used = [], 0
                while True:
                    word = words[k % len(words)]
                    if opening:
                        word, opening = word[1:].upper(), False
                    if line and used + space * 0.8 + face.getlength(word) > room:
                        break
                    used += face.getlength(word) + (space * 0.8 if line else 0)
                    line.append(word)
                    k += 1
                    if word.endswith(".") and k % 5 == 0:
                        break
                widths = [face.getlength(word) for word in line]
                gap = (room - sum(widths)) / max(1, len(line) - 1)
                gap = space if gap > space * (2.6 if line[-1].endswith(".") else 5) else gap
                at = x * FINE + (indent if held > 0 else 0)
                for word, width in zip(line, widths):
                    self.pen.text((at, y * FINE), word, font=face, fill=INK)
                    at += width + gap
                y, held = y + lead, held - 1
            if number:
                self.rule(x - GUTTER / 2, top, x - GUTTER / 2, bottom, 0.6, GREY)
        return k

    def photo(self, name, x, y, width, height, turn, tilt, caption, spread=62):
        """A cut from a panorama, through a halftone screen."""
        whole = np.asarray(Image.open(PRESS / f"{name}.jpg").convert("L").resize((4096, 2048), Image.LANCZOS)).astype(np.float32) / 255
        w, h = round(width * FINE), round(height * FINE)
        i, j = np.meshgrid((np.arange(w) + 0.5) / w * 2 - 1, (np.arange(h) + 0.5) / h * 2 - 1)
        half = np.tan(np.radians(spread) / 2)
        a, b = np.radians(turn), np.radians(tilt)
        px, py = i * half, -j * half * h / w
        up, ahead = py * np.cos(b) + np.sin(b), np.cos(b) - py * np.sin(b)
        yaw = np.arctan2(px, ahead) + a
        pitch = np.arctan2(up, np.hypot(px, ahead))
        picture = whole[np.clip((0.5 - pitch / np.pi) * 2048, 0, 2047).astype(int), ((yaw / (2 * np.pi) + 0.5) * 4096).astype(int) % 4096]
        low, high = np.percentile(picture, (2, 98))
        picture = np.clip((picture - low) / (high - low), 0, 1) ** 0.85 * 0.88 + 0.06
        screen = 2 * np.pi / (2.7 * FINE)
        y_, x_ = np.mgrid[0:h, 0:w]
        dots = (np.cos((x_ + y_) * screen * 0.7071) + np.cos((x_ - y_) * screen * 0.7071)) / 4 + 0.5
        printed = np.clip((picture - dots) * 5 + 0.5, 0, 1)
        self.sheet.paste(Image.fromarray((INK + (255 - INK) * printed).astype(np.uint8)), (round(x * FINE), round(y * FINE)))
        self.write(x, y + height + 5, caption, "italic", 11.5)
        return y + height + 24

    def box(self, column, columns, top, bottom, title, lines, kind="sans", size=15):
        x, width = self.left(column), self.span(columns)
        self.pen.rectangle([v * FINE for v in (x, top, x + width, bottom)], outline=INK, width=round(1.6 * FINE))
        y = self.headline(x + 8, top + 9, width - 16, [title], size * 1.7, "poster", 1.0)
        for words in lines:
            y = self.centred(x, y + 1, width, words, kind, size)

    def folio(self, left, middle, right):
        self.write(MARGIN, 26, left, "bold", 14), self.write(WIDE / 2, 26, middle, "italic", 14, anchor="ma"), self.write(WIDE - MARGIN, 26, right, "bold", 14, anchor="ra")
        self.rule(MARGIN, 47, WIDE - MARGIN, 47, 1.2)
        return 58

    def masthead(self, day, edition):
        self.write(WIDE / 2, 126, "The Evening Chronicle", "masthead", 101, anchor="ms")
        self.rule(MARGIN, 150, WIDE - MARGIN, 150, 2.4), self.rule(MARGIN, 154, WIDE - MARGIN, 154, 0.7)
        self.write(MARGIN, 159, edition, "text", 13), self.write(WIDE / 2, 159, day, "bold", 13, anchor="ma"), self.write(WIDE - MARGIN, 159, "PRICE 60p", "text", 13, anchor="ra")
        self.rule(MARGIN, 178, WIDE - MARGIN, 178, 0.7)
        return 192

    def done(self):
        return np.asarray(self.sheet.resize((WIDE, TALL), Image.LANCZOS)).astype(np.float32) / 255


def front():
    p = Page()
    y = p.headline(MARGIN, p.masthead("THURSDAY, OCTOBER 9", "No. 41,207 — LATE EDITION"), p.span(6), ["STAY INDOORS"], 208, squeeze=0.8)
    y = p.centred(MARGIN, y - 14, p.span(6), "Whole county told to lock its doors — “Do not answer to anyone who cannot say their name”", "italic", 24) + 8
    p.rule(MARGIN, y, WIDE - MARGIN, y)
    top = y + 12
    below = p.photo("street", p.left(2), top, p.span(4), 400, 8, 2, "Market Street at noon yesterday. By order of the police nobody has been allowed out since Tuesday.")
    p.text("indoors", (0, 1), top, 1090)
    p.text("indoors", (2, 3), below + 4, 1090, start=60, drop=False)
    q = p.headline(p.left(4), below + 6, p.span(2), ["“IT IS ONLY", "A FEVER”"], 44)
    p.text("fever", (4, 5), q + 4, 1090)
    p.rule(MARGIN, 1100, WIDE - MARGIN, 1100, 2)
    q = p.headline(p.left(0), 1114, p.span(3), ["CURFEW FROM SIX"], 58)
    p.text("curfew", (0, 1, 2), q + 6, TALL - 50)
    p.headline(p.left(3), 1114, p.span(1), ["BREAD GONE", "BY TEN"], 25), p.text("food", (3,), 1180, TALL - 50)
    p.box(4, 2, 1114, TALL - 50, "IF YOU ARE BITTEN", ["DO NOT GO HOME", "DO NOT BOARD A TRAIN", "TELL SOMEONE AT ONCE", "", "Dressing stations:", "Corn Exchange · Drill Hall", "St Bride's (closed)", "Mill Lane School", "", "ISSUED BY THE", "COUNTY MEDICAL OFFICER"], size=20)
    return p.done()


def notices():
    p = Page()
    y = p.folio("12", "The Evening Chronicle", "THURSDAY, OCTOBER 9")
    q = p.headline(MARGIN, y + 6, p.span(6), ["HAVE YOU SEEN THEM?"], 92)
    p.text("missing", range(6), q + 4, 560, drop=False)
    p.rule(MARGIN, 572, WIDE - MARGIN, 572, 2)
    q = p.headline(p.left(0), 588, p.span(4), ["LISTEN AT SIX, NOON AND SIX"], 46)
    below = p.photo("road", p.left(0), q + 4, p.span(4), 300, 20, 0, "The coast road on Wednesday. Cars were found with their doors open and their engines running.")
    p.text("radio", (0, 1, 2, 3), below + 4, 1210)
    p.box(4, 2, 588, 890, "WANTED", ["TINNED GOODS", "CANDLES · BATTERIES", "Best prices paid", "", "KNOCK TWICE", "AND SPEAK", "14 Tanner's Row"], size=21)
    p.box(4, 2, 904, 1210, "TIMBER & NAILS", ["Planks cut to any window", "Doors made fast", "WHILE STOCKS LAST", "", "J. ORRIN & SONS", "Canal Yard"], size=20)
    p.rule(MARGIN, 1222, WIDE - MARGIN, 1222, 2)
    p.headline(p.left(0), 1236, p.span(3), ["ALL MATCHES OFF"], 48), p.text("food", (0, 1, 2), 1290, TALL - 50, start=9)
    p.headline(p.left(3), 1236, p.span(3), ["TO OUR READERS"], 48), p.text("leader", (3, 4, 5), 1290, TALL - 50)
    return p.done()


def wards():
    p = Page()
    y = p.folio("4", "The Evening Chronicle", "FRIDAY, OCTOBER 10")
    q = p.headline(MARGIN, y + 6, p.span(6), ["HOSPITALS CLOSE", "THEIR DOORS"], 112)
    q = p.centred(MARGIN, q - 6, p.span(6), "Nurses chain the gates at St Bride's — “Nobody who came in went out again”", "italic", 23) + 8
    below = p.photo("ward", p.left(0), q, p.span(4), 380, 134, -13, "An empty ward at the General Infirmary, photographed on Wednesday evening.")
    p.text("hospitals", (4, 5), q, 1120)
    p.text("hospitals", (0, 1, 2, 3), below + 4, 1120, start=48, drop=False)
    p.rule(MARGIN, 1132, WIDE - MARGIN, 1132, 2)
    p.headline(p.left(0), 1146, p.span(4), ["DOCTORS' LETTER: “THEY STAND UP”"], 44), p.text("fever", (0, 1, 2, 3), 1200, TALL - 50, start=20)
    p.box(4, 2, 1146, TALL - 50, "BOIL ALL WATER", ["TEN MINUTES", "NOT ONE LESS", "", "COVER YOUR WINDOWS", "KEEP QUIET", "KEEP TOGETHER", "", "COUNTY COUNCIL"], size=23)
    return p.done()


def army():
    p = Page()
    y = p.folio("FRIDAY, OCTOBER 10", "The Evening Chronicle", "5")
    q = p.headline(MARGIN, y + 6, p.span(6), ["ARMY HOLDS", "THE BRIDGE"], 142, squeeze=0.95)
    below = p.photo("bridge", p.left(0), q + 2, p.span(6), 400, 54, 0, "The river bridge from the west bank, where the Second Battalion has been in position since Sunday night.", 78)
    p.text("bridge", range(6), below + 4, 1150)
    p.rule(MARGIN, 1162, WIDE - MARGIN, 1162, 2)
    p.headline(p.left(0), 1176, p.span(3), ["NO WORD FROM", "THE NORTH"], 44), p.text("radio", (0, 1, 2), 1278, TALL - 50, start=12)
    p.headline(p.left(3), 1176, p.span(3), ["NOISE DRAWS THEM,", "COUNCIL ADMITS"], 44), p.text("curfew", (3, 4, 5), 1278, TALL - 50, start=30)
    return p.done()


def last():
    p = Page()
    y = p.headline(MARGIN, p.masthead("SATURDAY, OCTOBER 11", "No. 41,209 — FINAL EDITION"), p.span(6), ["LAST TRAINS", "LEAVE TONIGHT"], 146, squeeze=0.9)
    y = p.centred(MARGIN, y - 8, p.span(6), "7.15, 8.40 and 10.05 — stamped passes only — one bag each", "italic", 25) + 8
    below = p.photo("station", p.left(1), y, p.span(5), 440, 72, 4, "The Central Station, cleared by troops at dawn. The gates will open at six.", 74)
    p.text("trains", (0,), y, 1200), p.text("trains", (1, 2, 3), below + 4, 1200, start=58, drop=False)
    q = p.headline(p.left(4), below + 6, p.span(2), ["TO OUR READERS"], 36)
    p.text("leader", (4, 5), q + 2, 1200)
    p.rule(MARGIN, 1212, WIDE - MARGIN, 1212, 2)
    p.headline(p.left(0), 1226, p.span(4), ["BRIDGE LOST AT DAWN"], 60), p.text("bridge", (0, 1, 2, 3), 1290, TALL - 50, start=40)
    p.box(4, 2, 1226, TALL - 50, "THIS PAPER", ["will print again", "when it can.", "", "GOD KEEP YOU ALL"], "italic", 26)
    return p.done()


def printed(name, pages, seed):
    page = np.hstack(pages)
    behind = page[:, ::-1]
    shape = page.shape
    paper = aged((shape[1], shape[0]), seed, "#beb294")
    paper *= (1 - 0.07 * (1 - behind))[..., None]
    worn = np.clip(0.9 + 0.09 * field(shape, 0.9, seed + 5, 0.6), 0.55, 1)
    save(f"{name}.jpg", blend(paper, rgb("#1d1b19"), (1 - page) * worn), 93)


if __name__ == "__main__":
    printed("newsouter", (notices(), front()), 900)
    printed("newsinner", (wards(), army()), 910)
    printed("newslast", (last(),), 920)
