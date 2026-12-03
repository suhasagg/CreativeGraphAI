"""Bounded raster image ingestion: verified decode, content hash, actual color palette."""
import hashlib,io,warnings
from PIL import Image,ImageOps
MAX_BYTES=5*1024*1024
Image.MAX_IMAGE_PIXELS=20_000_000

def inspect(data):
    if not data or len(data)>MAX_BYTES:raise ValueError('image size must be 1 byte–5 MiB')
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('error',Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(data)) as im:
                if im.format not in ('PNG','JPEG','WEBP') or getattr(im,'n_frames',1)!=1:raise ValueError('only static PNG/JPEG/WebP accepted')
                fmt=im.format; im.verify()
            with Image.open(io.BytesIO(data)) as im:
                im=ImageOps.exif_transpose(im); im.load(); size=im.size
                im=im.convert('RGB'); im.thumbnail((128,128)); quant=im.quantize(colors=5)
                palette=quant.getpalette(); colors=sorted(quant.getcolors(),reverse=True)
                hexes=['#%02x%02x%02x'%tuple(palette[i*3:i*3+3]) for _,i in colors]
    except Exception as exc:raise ValueError('invalid or unsupported raster image') from exc
    return {'digest':hashlib.sha256(data).hexdigest(),'format':fmt,'width':size[0],'height':size[1],'dominant_colors':hexes,'bytes':len(data)}
