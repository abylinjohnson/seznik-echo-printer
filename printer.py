import asyncio
from bleak import BleakClient
from PIL import Image, ImageEnhance
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# ─────────────────────────────────────────────
# CONFIG
# ─────────────────────────────────────────────
PRINTER_ADDRESS = os.getenv("PRINTER_ADDRESS")
WRITE_UUID      = os.getenv("WRITE_UUID")
WIDTH           = 384
BYTES_PER_ROW   = WIDTH // 8

CMD_FEED_PAPER  = 0xA1
CMD_DRAW_BITMAP = 0xA2
CMD_SET_ENERGY  = 0xAF
CMD_SET_QUALITY = 0xA4

CRC8_TABLE = [
    0x00,0x07,0x0e,0x09,0x1c,0x1b,0x12,0x15,0x38,0x3f,0x36,0x31,0x24,0x23,0x2a,0x2d,
    0x70,0x77,0x7e,0x79,0x6c,0x6b,0x62,0x65,0x48,0x4f,0x46,0x41,0x54,0x53,0x5a,0x5d,
    0xe0,0xe7,0xee,0xe9,0xfc,0xfb,0xf2,0xf5,0xd8,0xdf,0xd6,0xd1,0xc4,0xc3,0xca,0xcd,
    0x90,0x97,0x9e,0x99,0x8c,0x8b,0x82,0x85,0xa8,0xaf,0xa6,0xa1,0xb4,0xb3,0xba,0xbd,
    0xc7,0xc0,0xc9,0xce,0xdb,0xdc,0xd5,0xd2,0xff,0xf8,0xf1,0xf6,0xe3,0xe4,0xed,0xea,
    0xb7,0xb0,0xb9,0xbe,0xab,0xac,0xa5,0xa2,0x8f,0x88,0x81,0x86,0x93,0x94,0x9d,0x9a,
    0x27,0x20,0x29,0x2e,0x3b,0x3c,0x35,0x32,0x1f,0x18,0x11,0x16,0x03,0x04,0x0d,0x0a,
    0x57,0x50,0x59,0x5e,0x4b,0x4c,0x45,0x42,0x6f,0x68,0x61,0x66,0x73,0x74,0x7d,0x7a,
    0x89,0x8e,0x87,0x80,0x95,0x92,0x9b,0x9c,0xb1,0xb6,0xbf,0xb8,0xad,0xaa,0xa3,0xa4,
    0xf9,0xfe,0xf7,0xf0,0xe5,0xe2,0xeb,0xec,0xc1,0xc6,0xcf,0xc8,0xdd,0xda,0xd3,0xd4,
    0x69,0x6e,0x67,0x60,0x75,0x72,0x7b,0x7c,0x51,0x56,0x5f,0x58,0x4d,0x4a,0x43,0x44,
    0x19,0x1e,0x17,0x10,0x05,0x02,0x0b,0x0c,0x21,0x26,0x2f,0x28,0x3d,0x3a,0x33,0x34,
    0x4e,0x49,0x40,0x47,0x52,0x55,0x5c,0x5b,0x76,0x71,0x78,0x7f,0x6a,0x6d,0x64,0x63,
    0x3e,0x39,0x30,0x37,0x22,0x25,0x2c,0x2b,0x06,0x01,0x08,0x0f,0x1a,0x1d,0x14,0x13,
    0xae,0xa9,0xa0,0xa7,0xb2,0xb5,0xbc,0xbb,0x96,0x91,0x98,0x9f,0x8a,0x8d,0x84,0x83,
    0xde,0xd9,0xd0,0xd7,0xc2,0xc5,0xcc,0xcb,0xe6,0xe1,0xe8,0xef,0xfa,0xfd,0xf4,0xf3,
]


# ─────────────────────────────────────────────
# PROTOCOL HELPERS
# ─────────────────────────────────────────────
def crc8(data: list) -> int:
    crc = 0
    for byte in data:
        crc = CRC8_TABLE[(crc ^ byte) & 0xFF]
    return crc & 0xFF

def format_message(command, data: list) -> bytes:
    assert len(data) <= 255, f"Data too large: {len(data)}"
    packet = [0x51, 0x78, command, 0x00, len(data), 0x00] + data + [crc8(data), 0xFF]
    return bytes(packet)

def pack_row(pixels_row) -> list:
    row_bytes = []
    for x in range(0, len(pixels_row), 8):
        byte = 0
        for bit in range(8):
            if x + bit < len(pixels_row):
                if pixels_row[x + bit] == 0:
                    byte |= 1 << (7 - bit)
        row_bytes.append(byte)
    return row_bytes[::-1]

async def send_raw(client, data: bytes, chunk=20):
    for i in range(0, len(data), chunk):
        await client.write_gatt_char(WRITE_UUID, data[i:i + chunk], response=False)
        await asyncio.sleep(0.01)


# ─────────────────────────────────────────────
# IMAGE PROCESSING
# ─────────────────────────────────────────────
def prepare_image(
    source,             # file path, URL, or PIL Image object
    dither=True,        # True = Floyd-Steinberg (photos), False = hard threshold (logos)
    threshold=128,      # only used when dither=False
    contrast=2.0,       # boost contrast before conversion
    sharpness=2.0,      # boost sharpness before conversion
) -> Image.Image:
    """
    Accepts a file path (str), URL (str starting with http), or a PIL Image.
    Returns a ready-to-print 1-bit PIL Image of width=384.
    """
    if isinstance(source, Image.Image):
        img = source.convert("L")
    elif isinstance(source, str) and source.startswith("http"):
        import urllib.request, io
        with urllib.request.urlopen(source) as r:
            img = Image.open(io.BytesIO(r.read())).convert("L")
    else:
        img = Image.open(source).convert("L")

    img = ImageEnhance.Contrast(img).enhance(contrast)
    img = ImageEnhance.Sharpness(img).enhance(sharpness)

    aspect = img.height / img.width
    img = img.resize((WIDTH, int(WIDTH * aspect)), Image.LANCZOS)
    img = img.transpose(Image.FLIP_LEFT_RIGHT)

    if dither:
        img = img.convert("1", dither=Image.FLOYDSTEINBERG)
    else:
        img = img.point(lambda p: 0 if p < threshold else 255).convert("1")

    return img


# ─────────────────────────────────────────────
# PRINTER
# ─────────────────────────────────────────────
class SeznikPrinter:
    def __init__(self, address=PRINTER_ADDRESS, energy=0xC8):
        self.address = address
        self.energy  = energy

    async def _init_printer(self, client):
        await send_raw(client, format_message(CMD_SET_ENERGY, [self.energy, 0x00]))
        await asyncio.sleep(0.3)
        await send_raw(client, format_message(CMD_SET_QUALITY, [0x33]))
        await asyncio.sleep(0.3)

    async def _send_image(self, client, img: Image.Image):
        img_data   = list(img.getdata())
        total_rows = img.height
        for y in range(total_rows):
            row       = img_data[y * WIDTH:(y + 1) * WIDTH]
            row_bytes = pack_row(row)
            await send_raw(client, format_message(CMD_DRAW_BITMAP, row_bytes))
            if y % 50 == 0:
                print(f"  {int(y / total_rows * 100)}%...")
        await send_raw(client, format_message(CMD_FEED_PAPER, [0x70, 0x00]))

    async def print(
        self,
        source,         # file path, URL string, or PIL Image object
        dither=True,
        threshold=128,
        contrast=2.0,
        sharpness=2.0,
    ):
        """Main entry point — pass any image source and it prints."""
        print(f"Preparing image...")
        img = prepare_image(source, dither, threshold, contrast, sharpness)
        print(f"Image ready: {img.width}x{img.height}px")

        print(f"Connecting to {self.address}...")
        async with BleakClient(self.address) as client:
            print("Connected!")
            await self._init_printer(client)
            await self._send_image(client, img)
        print("Done!")