"""Render real CLI output to PNG screenshots for the README."""
import subprocess, sys
from PIL import Image, ImageDraw, ImageFont

def shot(cmd, path, title):
    out = subprocess.run([sys.executable, "sentinel.py"] + cmd,
                         capture_output=True, text=True, timeout=120).stdout
    text = f"$ python3 sentinel.py {' '.join(cmd)}\n\n" + out.strip()
    lines = text.splitlines()
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", 15)
    w = max(900, max(len(l) for l in lines) * 9 + 40)
    h = len(lines) * 21 + 70
    img = Image.new("RGB", (w, h), (13, 17, 23))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, w, 34], fill=(22, 27, 34))
    d.text((16, 9), title, font=font, fill=(88, 214, 141))
    y = 48
    for line in lines:
        color = (230, 237, 243)
        if line.strip().startswith("+"): color = (88, 214, 141)
        if line.strip().startswith("!"): color = (255, 170, 80)
        if "ALERT" in line or "watchlist" in line: color = (120, 200, 255)
        d.text((16, y), line, font=font, fill=color)
        y += 21
    img.save(path)
    print(path, img.size)

if __name__ == "__main__":
    shot(["scan", "--top", "8"], "docs/screenshots/scan.png", "Solana Long-Tail Sentinel — scan")
    shot(["token", "bonk"], "docs/screenshots/token-memo.png", "Solana Long-Tail Sentinel — token memo")
    shot(["ask", "what should I watch on Solana today?"], "docs/screenshots/ask.png", "Solana Long-Tail Sentinel — ask")
