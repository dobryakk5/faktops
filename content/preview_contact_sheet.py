"""Build a scene contact sheet from selected stills, without generating images."""
import argparse
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageOps

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('storyboard', type=Path)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    scenes = json.loads(args.storyboard.read_text(encoding='utf-8'))['scenes']
    if not scenes:
        parser.error('No scenes')
    cols = min(5, len(scenes))
    tile_w, tile_h, gutter = 240, 450, 12
    rows = (len(scenes) + cols - 1) // cols
    sheet = Image.new('RGB', (cols*(tile_w+gutter)+gutter, rows*(tile_h+gutter)+gutter), '#EEE6D7')
    draw = ImageDraw.Draw(sheet)
    missing = 0
    for idx, scene in enumerate(scenes):
        x, y = gutter+(idx%cols)*(tile_w+gutter), gutter+(idx//cols)*(tile_h+gutter)
        path = args.assets / scene['file']
        try:
            with Image.open(path) as im:
                resized = ImageOps.contain(im.convert('RGB'), (tile_w, 416))
                sheet.paste(resized, (x+(tile_w-resized.width)//2, y+(416-resized.height)//2))
        except (OSError, ValueError):
            missing += 1
            draw.rectangle((x,y,x+tile_w,y+416), outline='#91382F', width=2)
            draw.text((x+10,y+200), 'MISSING / INVALID', fill='#91382F')
            print(f'Missing or invalid: {path}')
        draw.text((x,y+424), f'{scene["id"]}  {scene["file"]}', fill='#252321')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(args.output)
    print(f'{args.output}; missing: {missing}')
    return 1 if missing else 0

if __name__ == '__main__':
    raise SystemExit(main())
