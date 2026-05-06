"""Generate realistic sample store aisle images for Next Best Action CoPilot.

Creates 3 pairs of baseline/current store shelf images with realistic
brand-style products, varied sizes, price labels, and shelf details.
"""

from PIL import Image, ImageDraw, ImageFont
import os

# --- Canvas ---
W, H = 1000, 750

# --- Color palette ---
BG_COLOR = (242, 240, 235)
SHELF_BOARD = (145, 120, 88)
SHELF_EDGE = (105, 85, 62)
SHELF_SHADOW = (130, 108, 78)
SIDE_PANEL = (125, 105, 80)
TITLE_BG = (25, 40, 58)
TITLE_FG = (255, 255, 255)
FLOOR_COLOR = (195, 190, 180)
FLOOR_TILE = (185, 180, 170)
PRICE_TAG_BG = (255, 255, 240)
PRICE_RED = (180, 30, 30)

# --- Fonts ---
def _font(size, bold=False):
    names = (
        ["arialbd.ttf", "segoeuib.ttf", "arial.ttf"] if bold
        else ["arial.ttf", "segoeui.ttf"]
    )
    for name in names:
        for prefix in ["", "C:/Windows/Fonts/"]:
            try:
                return ImageFont.truetype(prefix + name, size)
            except (IOError, OSError):
                continue
    return ImageFont.load_default()

FONT_TITLE = _font(28, bold=True)
FONT_LABEL = _font(11, bold=True)
FONT_SM = _font(8)
FONT_PRICE = _font(10, bold=True)
FONT_SECTION = _font(10, bold=True)
FONT_SECTION_SM = _font(8)

# --- Layout ---
NUM_SLOTS = 10
SLOT_PITCH = 82
LEFT_MARGIN = 80
PROD_W = 68
PROD_H_TALL = 115
PROD_H_MED = 95
PROD_H_SHORT = 78

SHELF_ZONES = [
    (58, 198),
    (202, 342),
    (346, 486),
    (490, 630),
]


# ════════════════════════════════════════════════
# Product definitions
# ════════════════════════════════════════════════

class Product:
    def __init__(self, name, brand, color, accent, height=PROD_H_TALL, price="$3.49"):
        self.name = name
        self.brand = brand
        self.color = color
        self.accent = accent
        self.height = height
        self.price = price

# Beverages
P_AQUA_PURE = Product("Purified", "AquaPure", (41, 128, 205), (30, 100, 170), PROD_H_TALL, "$1.29")
P_SPRING_H2O = Product("Spring", "CrystalH2O", (86, 165, 220), (60, 130, 185), PROD_H_TALL, "$1.49")
P_COLA_CLASSIC = Product("Classic", "RoyCola", (185, 28, 28), (140, 20, 20), PROD_H_TALL, "$2.19")
P_COLA_ZERO = Product("Zero", "RoyCola", (30, 30, 30), (60, 60, 60), PROD_H_TALL, "$2.19")
P_CITRUS_BURST = Product("Citrus", "SunBurst", (245, 166, 35), (210, 130, 15), PROD_H_MED, "$2.49")
P_ORANGE_JOY = Product("Orange", "FruitJoy", (230, 126, 34), (195, 100, 20), PROD_H_MED, "$3.29")
P_APPLE_JOY = Product("Apple", "FruitJoy", (88, 175, 65), (65, 140, 45), PROD_H_MED, "$3.29")
P_ENERGY_BOLT = Product("Original", "VoltBolt", (15, 200, 100), (10, 160, 75), PROD_H_TALL, "$3.99")
P_ENERGY_RUSH = Product("Berry", "RushFuel", (155, 50, 200), (120, 30, 160), PROD_H_TALL, "$3.99")
P_LEMON_FIZZ = Product("Lemon", "FizzPop", (220, 210, 50), (180, 170, 30), PROD_H_TALL, "$1.99")

# Snacks
P_CHIPS_ORIG = Product("Original", "CrunchMax", (218, 175, 32), (185, 145, 20), PROD_H_MED, "$4.29")
P_CHIPS_BBQ = Product("BBQ", "CrunchMax", (165, 65, 25), (130, 45, 15), PROD_H_MED, "$4.29")
P_CHIPS_SOUR = Product("SourCrm", "CrunchMax", (60, 160, 80), (40, 130, 60), PROD_H_MED, "$4.29")
P_PRETZELS = Product("Twisted", "SnapBite", (175, 140, 95), (140, 110, 70), PROD_H_SHORT, "$3.79")
P_CRACKERS_WH = Product("Wheat", "GoldBake", (195, 160, 110), (160, 130, 85), PROD_H_MED, "$3.49")
P_CRACKERS_CH = Product("Cheddar", "GoldBake", (220, 150, 30), (185, 120, 20), PROD_H_MED, "$3.49")
P_COOKIES_CHC = Product("ChocoChp", "SweetBit", (120, 70, 40), (90, 50, 25), PROD_H_MED, "$4.99")
P_COOKIES_VAN = Product("Vanilla", "SweetBit", (225, 200, 155), (190, 165, 120), PROD_H_MED, "$4.99")
P_CANDY_GUMMY = Product("Gummy", "FunChew", (200, 50, 120), (165, 35, 95), PROD_H_SHORT, "$2.99")
P_CANDY_SOUR = Product("SourBite", "TangPop", (180, 220, 40), (145, 185, 25), PROD_H_SHORT, "$2.99")

# Cereal
P_CORN_FLAKES = Product("Flakes", "GoldMorn", (230, 180, 30), (195, 145, 15), PROD_H_TALL, "$4.49")
P_BRAN_FLAKES = Product("Bran", "GoldMorn", (170, 130, 60), (135, 100, 40), PROD_H_TALL, "$4.49")
P_GRANOLA_HNY = Product("Honey", "NaturaCr", (155, 115, 55), (120, 85, 35), PROD_H_MED, "$5.79")
P_GRANOLA_BRY = Product("Berry", "NaturaCr", (140, 55, 110), (110, 35, 85), PROD_H_MED, "$5.79")
P_KIDS_CHOCO = Product("ChocoO's", "FunStart", (60, 135, 210), (40, 105, 175), PROD_H_TALL, "$4.99")
P_KIDS_FRUITY = Product("FrootLps", "FunStart", (220, 65, 100), (185, 45, 75), PROD_H_TALL, "$4.99")
P_OATMEAL_OG = Product("Classic", "WarmOats", (195, 165, 130), (160, 135, 100), PROD_H_MED, "$3.99")
P_OATMEAL_MAP = Product("Maple", "WarmOats", (175, 125, 65), (140, 95, 40), PROD_H_MED, "$3.99")

# Dairy & Refrigerated
P_MILK_WHOLE = Product("Whole", "DairyLnd", (240, 240, 245), (200, 200, 210), PROD_H_TALL, "$4.29")
P_MILK_2PCT = Product("2%", "DairyLnd", (170, 210, 240), (135, 175, 205), PROD_H_TALL, "$4.29")
P_MILK_OAT = Product("OatMilk", "PlantLfe", (215, 195, 155), (180, 160, 120), PROD_H_TALL, "$5.49")
P_MILK_ALMOND = Product("Almond", "PlantLfe", (190, 165, 130), (155, 130, 95), PROD_H_TALL, "$5.49")
P_YOGURT_STRW = Product("Strawby", "CulturCp", (230, 95, 115), (195, 65, 85), PROD_H_SHORT, "$1.49")
P_YOGURT_VAN = Product("Vanilla", "CulturCp", (245, 230, 190), (210, 195, 155), PROD_H_SHORT, "$1.49")
P_YOGURT_BLUE = Product("Blubery", "CulturCp", (100, 110, 195), (70, 80, 160), PROD_H_SHORT, "$1.49")
P_CHEESE_CHED = Product("Cheddar", "AgeFarm", (230, 175, 45), (195, 140, 25), PROD_H_MED, "$6.49")
P_CHEESE_MOZZ = Product("Mozarel", "AgeFarm", (245, 240, 225), (210, 205, 190), PROD_H_MED, "$5.99")
P_CHEESE_SWISS = Product("Swiss", "AgeFarm", (240, 220, 140), (205, 185, 110), PROD_H_MED, "$6.99")
P_BUTTER_SALT = Product("Salted", "CrmryGld", (245, 225, 120), (210, 190, 85), PROD_H_SHORT, "$4.99")
P_BUTTER_UNSL = Product("Unsaltd", "CrmryGld", (250, 240, 180), (215, 205, 145), PROD_H_SHORT, "$4.99")


# ════════════════════════════════════════════════
# Drawing helpers
# ════════════════════════════════════════════════

def _draw_shelf_frame(draw):
    for sx in [(32, 60), (900, 928)]:
        draw.rectangle([sx[0], 52, sx[1], 638], fill=SIDE_PANEL, outline=SHELF_EDGE, width=2)
        for gy in range(60, 635, 18):
            draw.line([sx[0] + 4, gy, sx[1] - 4, gy], fill=(115, 95, 70), width=1)

    for _, zb in SHELF_ZONES:
        by = zb - 12
        draw.rectangle([32, by + 14, 928, by + 20], fill=SHELF_SHADOW)
        draw.rectangle([32, by, 928, by + 14], fill=SHELF_BOARD, outline=SHELF_EDGE, width=2)
        draw.line([34, by + 1, 926, by + 1], fill=(160, 138, 105), width=1)

    draw.rectangle([32, 52, 928, 60], fill=SHELF_BOARD, outline=SHELF_EDGE, width=2)
    draw.rectangle([0, 640, W, H], fill=FLOOR_COLOR)
    for fx in range(0, W, 80):
        draw.line([fx, 640, fx, H], fill=FLOOR_TILE, width=1)
    draw.line([0, 685, W, 685], fill=FLOOR_TILE, width=1)


def _draw_title_bar(draw, text):
    draw.rectangle([0, 0, W, 50], fill=TITLE_BG)
    bb = draw.textbbox((0, 0), text, font=FONT_TITLE)
    tw = bb[2] - bb[0]
    cx = (W - tw) // 2
    draw.rectangle([cx - 20, 4, cx + tw + 20, 46], fill=(35, 55, 78), outline=(60, 80, 105), width=1)
    draw.text((cx, 9), text, fill=TITLE_FG, font=FONT_TITLE)


def _slot_xy(shelf_idx, pos_idx, prod_height):
    _, zb = SHELF_ZONES[shelf_idx]
    board_y = zb - 12
    x = LEFT_MARGIN + pos_idx * SLOT_PITCH
    y = board_y - prod_height - 3
    return x, y


def _draw_product(draw, shelf_idx, pos_idx, product,
                  fallen=False, pushed_back=False):
    ph = product.height
    x, y = _slot_xy(shelf_idx, pos_idx, ph)

    if pushed_back:
        m = 16
        faded = tuple(min(255, c + 100) for c in product.color)
        draw.rectangle([x + m, y + ph // 2, x + PROD_W - m, y + ph],
                       fill=faded, outline=(180, 180, 175), width=1)
        return

    if fallen:
        fh = 24
        fw = PROD_W + 10
        fy = y + ph - fh
        draw.rectangle([x - 5, fy, x + fw - 5, fy + fh],
                       fill=product.color, outline=(50, 50, 50), width=2)
        draw.text((x + 2, fy + 6), product.brand[:8], fill=(255, 255, 255), font=FONT_SM)
        return

    # Upright product
    darker = tuple(max(0, c - 35) for c in product.color)
    draw.rectangle([x, y, x + PROD_W, y + ph],
                   fill=product.color, outline=(45, 45, 45), width=2)
    draw.rectangle([x + PROD_W - 6, y + 2, x + PROD_W - 2, y + ph - 2],
                   fill=darker)

    # Brand band
    band_y = y + 6
    draw.rectangle([x + 5, band_y, x + PROD_W - 5, band_y + 18],
                   fill=product.accent, outline=product.accent)
    bb = draw.textbbox((0, 0), product.brand, font=FONT_SM)
    bw = bb[2] - bb[0]
    draw.text((x + (PROD_W - bw) // 2, band_y + 4), product.brand,
              fill=(255, 255, 255), font=FONT_SM)

    # Product label card
    label_y = y + 28
    label_h = 32
    draw.rectangle([x + 7, label_y, x + PROD_W - 7, label_y + label_h],
                   fill=(255, 255, 248), outline=product.accent, width=1)
    bb2 = draw.textbbox((0, 0), product.name, font=FONT_LABEL)
    nw = bb2[2] - bb2[0]
    draw.text((x + (PROD_W - nw) // 2, label_y + 8), product.name,
              fill=(40, 40, 40), font=FONT_LABEL)

    sizes = ["12 oz", "16 oz", "8 oz", "1 lb", "6 oz", "14 oz"]
    sz = sizes[hash(product.name + product.brand) % len(sizes)]
    bb3 = draw.textbbox((0, 0), sz, font=FONT_SM)
    sw = bb3[2] - bb3[0]
    draw.text((x + (PROD_W - sw) // 2, label_y + 22), sz,
              fill=(120, 120, 120), font=FONT_SM)

    # Price tag
    price_y = y + ph - 20
    draw.rectangle([x + 10, price_y, x + PROD_W - 10, price_y + 16],
                   fill=PRICE_TAG_BG, outline=(200, 200, 190), width=1)
    bb4 = draw.textbbox((0, 0), product.price, font=FONT_PRICE)
    pw = bb4[2] - bb4[0]
    draw.text((x + (PROD_W - pw) // 2, price_y + 1), product.price,
              fill=PRICE_RED, font=FONT_PRICE)


def _draw_empty_slot(draw, shelf_idx, pos_idx, height=PROD_H_TALL):
    x, y = _slot_xy(shelf_idx, pos_idx, height)
    draw.rectangle([x + 10, y + 10, x + PROD_W - 10, y + height - 10],
                   outline=(205, 200, 192), width=1)
    cx = x + PROD_W // 2
    cy = y + height // 2
    draw.text((cx - 12, cy - 5), "empty", fill=(195, 190, 182), font=FONT_SM)


def _draw_section_labels(draw, labels):
    for i, (lbl, sublbl) in enumerate(labels):
        _, zb = SHELF_ZONES[i]
        mid = (SHELF_ZONES[i][0] + zb) // 2 - 12
        draw.rectangle([2, mid - 2, 30, mid + 24], fill=(60, 75, 95), outline=(80, 100, 125), width=1)
        draw.text((5, mid), lbl, fill=(255, 255, 255), font=FONT_SECTION)
        draw.text((5, mid + 13), sublbl, fill=(200, 210, 225), font=FONT_SECTION_SM)


def _new_canvas(title):
    img = Image.new("RGB", (W, H), BG_COLOR)
    draw = ImageDraw.Draw(img)
    _draw_title_bar(draw, title)
    _draw_shelf_frame(draw)
    return img, draw


# ════════════════════════════════════════════════
# Beverages Aisle
# ════════════════════════════════════════════════

BEVERAGE_SECTIONS = [("WATER", "Shelf 1"), ("SODA", "Shelf 2"), ("JUICE", "Shelf 3"), ("ENRGY", "Shelf 4")]

BEVERAGE_BASELINE = [
    [P_AQUA_PURE, P_SPRING_H2O, P_AQUA_PURE, P_SPRING_H2O, P_AQUA_PURE,
     P_SPRING_H2O, P_AQUA_PURE, P_SPRING_H2O, P_AQUA_PURE, P_SPRING_H2O],
    [P_COLA_CLASSIC, P_COLA_CLASSIC, P_COLA_ZERO, P_COLA_CLASSIC, P_COLA_ZERO,
     P_LEMON_FIZZ, P_LEMON_FIZZ, P_COLA_CLASSIC, P_COLA_ZERO, P_LEMON_FIZZ],
    [P_ORANGE_JOY, P_APPLE_JOY, P_ORANGE_JOY, P_APPLE_JOY, P_ORANGE_JOY,
     P_CITRUS_BURST, P_CITRUS_BURST, P_APPLE_JOY, P_ORANGE_JOY, P_CITRUS_BURST],
    [P_ENERGY_BOLT, P_ENERGY_RUSH, P_ENERGY_BOLT, P_ENERGY_RUSH, P_ENERGY_BOLT,
     P_ENERGY_RUSH, P_ENERGY_BOLT, P_ENERGY_RUSH, P_ENERGY_BOLT, P_ENERGY_RUSH],
]


def create_beverages_baseline():
    img, draw = _new_canvas("BEVERAGES  ·  AISLE 3")
    _draw_section_labels(draw, BEVERAGE_SECTIONS)
    for si, row in enumerate(BEVERAGE_BASELINE):
        for pi, prod in enumerate(row):
            _draw_product(draw, si, pi, prod)
    return img


def create_beverages_current():
    img, draw = _new_canvas("BEVERAGES  ·  AISLE 3")
    _draw_section_labels(draw, BEVERAGE_SECTIONS)
    for p in range(10):
        prod = BEVERAGE_BASELINE[0][p]
        if p in (1, 4, 8):
            _draw_empty_slot(draw, 0, p, prod.height)
        else:
            _draw_product(draw, 0, p, prod)
    for p in range(10):
        if p == 2:
            _draw_product(draw, 1, p, P_ORANGE_JOY)
        elif p == 7:
            _draw_empty_slot(draw, 1, p, BEVERAGE_BASELINE[1][p].height)
        else:
            _draw_product(draw, 1, p, BEVERAGE_BASELINE[1][p])
    for p in range(10):
        prod = BEVERAGE_BASELINE[2][p]
        if p == 3:
            _draw_product(draw, 2, p, prod, fallen=True)
        elif p == 6:
            _draw_empty_slot(draw, 2, p, prod.height)
        else:
            _draw_product(draw, 2, p, prod)
    for p in range(10):
        prod = BEVERAGE_BASELINE[3][p]
        if p == 1:
            _draw_product(draw, 3, p, prod, pushed_back=True)
        elif p in (5, 9):
            _draw_empty_slot(draw, 3, p, prod.height)
        else:
            _draw_product(draw, 3, p, prod)
    return img


# ════════════════════════════════════════════════
# Snacks Aisle
# ════════════════════════════════════════════════

SNACK_SECTIONS = [("CHIPS", "Shelf 1"), ("CRACK", "Shelf 2"), ("COOKY", "Shelf 3"), ("CANDY", "Shelf 4")]

SNACK_BASELINE = [
    [P_CHIPS_ORIG, P_CHIPS_BBQ, P_CHIPS_ORIG, P_CHIPS_SOUR, P_CHIPS_BBQ,
     P_CHIPS_ORIG, P_CHIPS_SOUR, P_CHIPS_BBQ, P_CHIPS_ORIG, P_CHIPS_SOUR],
    [P_CRACKERS_WH, P_CRACKERS_CH, P_PRETZELS, P_CRACKERS_WH, P_CRACKERS_CH,
     P_PRETZELS, P_CRACKERS_WH, P_CRACKERS_CH, P_PRETZELS, P_CRACKERS_WH],
    [P_COOKIES_CHC, P_COOKIES_VAN, P_COOKIES_CHC, P_COOKIES_VAN, P_COOKIES_CHC,
     P_COOKIES_VAN, P_COOKIES_CHC, P_COOKIES_VAN, P_COOKIES_CHC, P_COOKIES_VAN],
    [P_CANDY_GUMMY, P_CANDY_SOUR, P_CANDY_GUMMY, P_CANDY_SOUR, P_CANDY_GUMMY,
     P_CANDY_SOUR, P_CANDY_GUMMY, P_CANDY_SOUR, P_CANDY_GUMMY, P_CANDY_SOUR],
]


def create_snacks_baseline():
    img, draw = _new_canvas("SNACKS  ·  AISLE 5")
    _draw_section_labels(draw, SNACK_SECTIONS)
    for si, row in enumerate(SNACK_BASELINE):
        for pi, prod in enumerate(row):
            _draw_product(draw, si, pi, prod)
    return img


def create_snacks_current():
    img, draw = _new_canvas("SNACKS  ·  AISLE 5")
    _draw_section_labels(draw, SNACK_SECTIONS)
    for p in range(10):
        prod = SNACK_BASELINE[0][p]
        if p in (0, 3):
            _draw_empty_slot(draw, 0, p, prod.height)
        elif p == 7:
            _draw_product(draw, 0, p, P_CANDY_GUMMY)
        else:
            _draw_product(draw, 0, p, prod)
    for p in range(10):
        prod = SNACK_BASELINE[1][p]
        if p in (2, 6):
            _draw_product(draw, 1, p, prod, fallen=True)
        else:
            _draw_product(draw, 1, p, prod)
    for p in range(10):
        prod = SNACK_BASELINE[2][p]
        if p == 1:
            _draw_empty_slot(draw, 2, p, prod.height)
        elif p == 8:
            _draw_product(draw, 2, p, P_CHIPS_ORIG)
        else:
            _draw_product(draw, 2, p, prod)
    for p in range(10):
        prod = SNACK_BASELINE[3][p]
        if p in (2, 5, 7):
            _draw_empty_slot(draw, 3, p, prod.height)
        else:
            _draw_product(draw, 3, p, prod)
    return img


# ════════════════════════════════════════════════
# Cereal Aisle
# ════════════════════════════════════════════════

CEREAL_SECTIONS = [("FLAKE", "Shelf 1"), ("GRNLA", "Shelf 2"), ("KIDS", "Shelf 3"), ("OATS", "Shelf 4")]

CEREAL_BASELINE = [
    [P_CORN_FLAKES, P_BRAN_FLAKES, P_CORN_FLAKES, P_BRAN_FLAKES, P_CORN_FLAKES,
     P_BRAN_FLAKES, P_CORN_FLAKES, P_BRAN_FLAKES, P_CORN_FLAKES, P_BRAN_FLAKES],
    [P_GRANOLA_HNY, P_GRANOLA_BRY, P_GRANOLA_HNY, P_GRANOLA_BRY, P_GRANOLA_HNY,
     P_GRANOLA_BRY, P_GRANOLA_HNY, P_GRANOLA_BRY, P_GRANOLA_HNY, P_GRANOLA_BRY],
    [P_KIDS_CHOCO, P_KIDS_FRUITY, P_KIDS_CHOCO, P_KIDS_FRUITY, P_KIDS_CHOCO,
     P_KIDS_FRUITY, P_KIDS_CHOCO, P_KIDS_FRUITY, P_KIDS_CHOCO, P_KIDS_FRUITY],
    [P_OATMEAL_OG, P_OATMEAL_MAP, P_OATMEAL_OG, P_OATMEAL_MAP, P_OATMEAL_OG,
     P_OATMEAL_MAP, P_OATMEAL_OG, P_OATMEAL_MAP, P_OATMEAL_OG, P_OATMEAL_MAP],
]


def create_cereal_baseline():
    img, draw = _new_canvas("CEREAL  ·  AISLE 7")
    _draw_section_labels(draw, CEREAL_SECTIONS)
    for si, row in enumerate(CEREAL_BASELINE):
        for pi, prod in enumerate(row):
            _draw_product(draw, si, pi, prod)
    return img


def create_cereal_current():
    img, draw = _new_canvas("CEREAL  ·  AISLE 7")
    _draw_section_labels(draw, CEREAL_SECTIONS)
    for p in range(10):
        prod = CEREAL_BASELINE[0][p]
        if p == 1:
            _draw_empty_slot(draw, 0, p, prod.height)
        elif p == 5:
            _draw_product(draw, 0, p, prod, fallen=True)
        else:
            _draw_product(draw, 0, p, prod)
    for p in range(10):
        prod = CEREAL_BASELINE[1][p]
        if p in (0, 4, 7):
            _draw_empty_slot(draw, 1, p, prod.height)
        else:
            _draw_product(draw, 1, p, prod)
    for p in range(10):
        prod = CEREAL_BASELINE[2][p]
        if p == 3:
            _draw_product(draw, 2, p, P_GRANOLA_HNY)
        elif p in (6, 8):
            _draw_empty_slot(draw, 2, p, prod.height)
        else:
            _draw_product(draw, 2, p, prod)
    for p in range(10):
        prod = CEREAL_BASELINE[3][p]
        if p == 4:
            _draw_product(draw, 3, p, prod, fallen=True)
        elif p == 8:
            _draw_product(draw, 3, p, prod, pushed_back=True)
        elif p == 9:
            _draw_empty_slot(draw, 3, p, prod.height)
        else:
            _draw_product(draw, 3, p, prod)
    return img


# ════════════════════════════════════════════════
# Dairy & Refrigerated Aisle (cold case style)
# ════════════════════════════════════════════════

# Refrigerated case colors
CASE_BG = (230, 238, 245)
CASE_FRAME = (180, 190, 200)
CASE_EDGE = (140, 150, 165)
CASE_SHELF = (200, 210, 220)
CASE_GLASS_TINT = (215, 228, 240)
CASE_TITLE_BG = (20, 75, 140)
CASE_FLOOR = (210, 215, 220)

DAIRY_SECTIONS = [("MILK", "Shelf 1"), ("YOGRT", "Shelf 2"), ("CHESE", "Shelf 3"), ("BUTTR", "Shelf 4")]


def _draw_fridge_frame(draw):
    """Draw a refrigerated display case frame with glass-door look."""
    # Outer metal frame
    draw.rectangle([28, 48, 932, 642], fill=CASE_BG, outline=CASE_EDGE, width=3)

    # Side pillars (metallic)
    for sx in [(28, 62), (898, 932)]:
        draw.rectangle([sx[0], 48, sx[1], 642], fill=CASE_FRAME, outline=CASE_EDGE, width=2)
        # Metal sheen lines
        mid = (sx[0] + sx[1]) // 2
        draw.line([mid, 52, mid, 638], fill=(195, 205, 215), width=2)
        for gy in range(55, 640, 30):
            draw.line([sx[0] + 3, gy, sx[1] - 3, gy], fill=(170, 180, 192), width=1)

    # Shelf rails (metal with blue-white tint)
    for _, zb in SHELF_ZONES:
        by = zb - 12
        # Glass reflection line above shelf
        draw.line([64, by - 2, 896, by - 2], fill=CASE_GLASS_TINT, width=1)
        # Main shelf
        draw.rectangle([62, by, 898, by + 12], fill=CASE_SHELF, outline=CASE_EDGE, width=1)
        # Highlight on top
        draw.line([64, by + 1, 896, by + 1], fill=(220, 228, 235), width=1)

    # Top rail
    draw.rectangle([28, 48, 932, 58], fill=CASE_FRAME, outline=CASE_EDGE, width=2)

    # Glass door handles (two vertical bars)
    for hx in [460, 500]:
        draw.rectangle([hx, 55, hx + 4, 640], fill=(160, 170, 185), outline=(140, 150, 165), width=1)
        draw.line([hx + 2, 55, hx + 2, 640], fill=(190, 200, 215), width=1)

    # Temperature indicator top-right
    draw.rectangle([820, 52, 892, 72], fill=(20, 60, 120), outline=CASE_EDGE, width=1)
    draw.text((828, 55), "38°F", fill=(130, 230, 255), font=_font(12, bold=True))

    # Floor (reflective tile)
    draw.rectangle([0, 644, W, H], fill=CASE_FLOOR)
    for fx in range(0, W, 60):
        draw.line([fx, 644, fx, H], fill=(200, 206, 212), width=1)
    draw.line([0, 690, W, 690], fill=(200, 206, 212), width=1)
    # Subtle reflection
    draw.rectangle([60, 644, 900, 660], fill=(220, 228, 236))


def _draw_fridge_title(draw, text):
    """Title bar for refrigerated case."""
    draw.rectangle([0, 0, W, 46], fill=CASE_TITLE_BG)
    # Frost/cold accent line
    draw.line([0, 46, W, 46], fill=(100, 175, 235), width=2)
    bb = draw.textbbox((0, 0), text, font=FONT_TITLE)
    tw = bb[2] - bb[0]
    cx = (W - tw) // 2
    # Snowflake icon area
    draw.text((cx - 30, 8), "❄", fill=(180, 220, 255), font=_font(18))
    draw.text((cx, 7), text, fill=(255, 255, 255), font=FONT_TITLE)
    draw.text((cx + tw + 12, 8), "❄", fill=(180, 220, 255), font=_font(18))


def _draw_fridge_section_labels(draw, labels):
    for i, (lbl, sublbl) in enumerate(labels):
        _, zb = SHELF_ZONES[i]
        mid = (SHELF_ZONES[i][0] + zb) // 2 - 12
        draw.rectangle([2, mid - 2, 27, mid + 24], fill=(20, 70, 130), outline=(50, 100, 160), width=1)
        draw.text((4, mid), lbl, fill=(200, 225, 255), font=FONT_SECTION)
        draw.text((4, mid + 13), sublbl, fill=(160, 190, 225), font=FONT_SECTION_SM)


def _new_fridge_canvas(title):
    img = Image.new("RGB", (W, H), CASE_BG)
    draw = ImageDraw.Draw(img)
    _draw_fridge_title(draw, title)
    _draw_fridge_frame(draw)
    return img, draw


def _draw_dairy_product(draw, shelf_idx, pos_idx, product,
                        fallen=False, pushed_back=False):
    """Draw a dairy product with a slightly different look — rounded feel, cold tint."""
    ph = product.height
    x, y = _slot_xy(shelf_idx, pos_idx, ph)

    if pushed_back:
        m = 16
        faded = tuple(min(255, c + 80) for c in product.color)
        draw.rectangle([x + m, y + ph // 2, x + PROD_W - m, y + ph],
                       fill=faded, outline=(200, 208, 215), width=1)
        return

    if fallen:
        fh = 24
        fw = PROD_W + 10
        fy = y + ph - fh
        draw.rectangle([x - 5, fy, x + fw - 5, fy + fh],
                       fill=product.color, outline=(120, 130, 145), width=2)
        draw.text((x + 2, fy + 6), product.brand[:8], fill=(60, 60, 70), font=FONT_SM)
        return

    # Upright product — slight cold sheen
    draw.rectangle([x, y, x + PROD_W, y + ph],
                   fill=product.color, outline=(120, 130, 145), width=2)
    # Cold condensation effect — lighter vertical stripe
    draw.rectangle([x + PROD_W - 8, y + 3, x + PROD_W - 2, y + ph - 3],
                   fill=tuple(min(255, c + 25) for c in product.color))
    # Frost shimmer at top
    draw.rectangle([x + 2, y + 2, x + PROD_W - 2, y + 8],
                   fill=tuple(min(255, c + 40) for c in product.color))

    # Brand band
    band_y = y + 12
    draw.rectangle([x + 5, band_y, x + PROD_W - 5, band_y + 18],
                   fill=product.accent, outline=product.accent)
    bb = draw.textbbox((0, 0), product.brand, font=FONT_SM)
    bw = bb[2] - bb[0]
    draw.text((x + (PROD_W - bw) // 2, band_y + 4), product.brand,
              fill=(255, 255, 255), font=FONT_SM)

    # Product label card
    label_y = y + 34
    label_h = 28
    draw.rectangle([x + 7, label_y, x + PROD_W - 7, label_y + label_h],
                   fill=(255, 255, 252), outline=product.accent, width=1)
    bb2 = draw.textbbox((0, 0), product.name, font=FONT_LABEL)
    nw = bb2[2] - bb2[0]
    draw.text((x + (PROD_W - nw) // 2, label_y + 7), product.name,
              fill=(40, 40, 50), font=FONT_LABEL)

    # Price tag
    price_y = y + ph - 18
    draw.rectangle([x + 10, price_y, x + PROD_W - 10, price_y + 14],
                   fill=(240, 245, 255), outline=(180, 190, 200), width=1)
    bb4 = draw.textbbox((0, 0), product.price, font=FONT_PRICE)
    pw = bb4[2] - bb4[0]
    draw.text((x + (PROD_W - pw) // 2, price_y + 1), product.price,
              fill=(30, 80, 160), font=FONT_PRICE)


def _draw_dairy_empty(draw, shelf_idx, pos_idx, height=PROD_H_TALL):
    x, y = _slot_xy(shelf_idx, pos_idx, height)
    draw.rectangle([x + 8, y + 8, x + PROD_W - 8, y + height - 8],
                   outline=(200, 210, 220), width=1)
    cx = x + PROD_W // 2
    cy = y + height // 2
    draw.text((cx - 12, cy - 5), "empty", fill=(185, 195, 210), font=FONT_SM)


DAIRY_BASELINE = [
    # Shelf 0 — Milk
    [P_MILK_WHOLE, P_MILK_WHOLE, P_MILK_2PCT, P_MILK_2PCT, P_MILK_WHOLE,
     P_MILK_OAT, P_MILK_OAT, P_MILK_ALMOND, P_MILK_ALMOND, P_MILK_OAT],
    # Shelf 1 — Yogurt
    [P_YOGURT_STRW, P_YOGURT_VAN, P_YOGURT_BLUE, P_YOGURT_STRW, P_YOGURT_VAN,
     P_YOGURT_BLUE, P_YOGURT_STRW, P_YOGURT_VAN, P_YOGURT_BLUE, P_YOGURT_STRW],
    # Shelf 2 — Cheese
    [P_CHEESE_CHED, P_CHEESE_MOZZ, P_CHEESE_SWISS, P_CHEESE_CHED, P_CHEESE_MOZZ,
     P_CHEESE_SWISS, P_CHEESE_CHED, P_CHEESE_MOZZ, P_CHEESE_SWISS, P_CHEESE_CHED],
    # Shelf 3 — Butter
    [P_BUTTER_SALT, P_BUTTER_UNSL, P_BUTTER_SALT, P_BUTTER_UNSL, P_BUTTER_SALT,
     P_BUTTER_UNSL, P_BUTTER_SALT, P_BUTTER_UNSL, P_BUTTER_SALT, P_BUTTER_UNSL],
]


def create_dairy_baseline():
    img, draw = _new_fridge_canvas("DAIRY & REFRIGERATED  ·  AISLE 9")
    _draw_fridge_section_labels(draw, DAIRY_SECTIONS)
    for si, row in enumerate(DAIRY_BASELINE):
        for pi, prod in enumerate(row):
            _draw_dairy_product(draw, si, pi, prod)
    return img


def create_dairy_current():
    img, draw = _new_fridge_canvas("DAIRY & REFRIGERATED  ·  AISLE 9")
    _draw_fridge_section_labels(draw, DAIRY_SECTIONS)
    # Shelf 0 — Milk: gaps at 0, 3; yogurt misplaced at 7; pushed back at 9
    for p in range(10):
        prod = DAIRY_BASELINE[0][p]
        if p in (0, 3):
            _draw_dairy_empty(draw, 0, p, prod.height)
        elif p == 7:
            _draw_dairy_product(draw, 0, p, P_YOGURT_STRW)  # wrong product
        elif p == 9:
            _draw_dairy_product(draw, 0, p, prod, pushed_back=True)
        else:
            _draw_dairy_product(draw, 0, p, prod)
    # Shelf 1 — Yogurt: fallen at 1, gaps at 4, 8
    for p in range(10):
        prod = DAIRY_BASELINE[1][p]
        if p == 1:
            _draw_dairy_product(draw, 1, p, prod, fallen=True)
        elif p in (4, 8):
            _draw_dairy_empty(draw, 1, p, prod.height)
        else:
            _draw_dairy_product(draw, 1, p, prod)
    # Shelf 2 — Cheese: gaps at 2, 5; milk misplaced at 8
    for p in range(10):
        prod = DAIRY_BASELINE[2][p]
        if p in (2, 5):
            _draw_dairy_empty(draw, 2, p, prod.height)
        elif p == 8:
            _draw_dairy_product(draw, 2, p, P_MILK_2PCT)  # wrong product
        else:
            _draw_dairy_product(draw, 2, p, prod)
    # Shelf 3 — Butter: fallen at 3, gaps at 6, 7; pushed back at 0
    for p in range(10):
        prod = DAIRY_BASELINE[3][p]
        if p == 0:
            _draw_dairy_product(draw, 3, p, prod, pushed_back=True)
        elif p == 3:
            _draw_dairy_product(draw, 3, p, prod, fallen=True)
        elif p in (6, 7):
            _draw_dairy_empty(draw, 3, p, prod.height)
        else:
            _draw_dairy_product(draw, 3, p, prod)
    return img


# ════════════════════════════════════════════════
# Main
# ════════════════════════════════════════════════

def generate_all(output_dir="."):
    baseline_dir = os.path.join(output_dir, "samples", "baseline")
    current_dir = os.path.join(output_dir, "samples", "current")
    os.makedirs(baseline_dir, exist_ok=True)
    os.makedirs(current_dir, exist_ok=True)

    pairs = [
        ("beverages_aisle", create_beverages_baseline, create_beverages_current),
        ("snacks_aisle", create_snacks_baseline, create_snacks_current),
        ("cereal_aisle", create_cereal_baseline, create_cereal_current),
        ("dairy_aisle", create_dairy_baseline, create_dairy_current),
    ]

    for name, base_fn, curr_fn in pairs:
        bp = os.path.join(baseline_dir, f"{name}.png")
        cp = os.path.join(current_dir, f"{name}.png")
        base_fn().save(bp)
        print(f"  ✓ {bp}")
        curr_fn().save(cp)
        print(f"  ✓ {cp}")

    print(f"\nGenerated {len(pairs) * 2} sample images.")


if __name__ == "__main__":
    generate_all()
