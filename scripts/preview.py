#!/usr/bin/env python

import os, io, re, yaml, toml, sys, base64, math
from termcolor import cprint
from PIL import Image, ImageFont, ImageDraw, UnidentifiedImageError
import xml.etree.ElementTree as ET
from pathlib import Path
import tempfile

sys.path.append(os.path.dirname(__file__))
from PyHugo import Config, Post, Content

try:
    import pyvips
except (ImportError, OSError):
    pyvips = None

contentPath = "./content"
maxImageDimension = 17500

namespaces = {
    "svg": "http://www.w3.org/2000/svg",
    "xlink": "http://www.w3.org/1999/xlink",
}

Image.MAX_IMAGE_PIXELS = maxImageDimension * maxImageDimension


def loadImageAsPNGBytes(path):
    """
    Load any image libvips understands (including formats PIL can't read,
    e.g. JXL) and return it re-encoded as PNG bytes, entirely in memory.
    """
    if pyvips is None:
        raise RuntimeError("pyvips is not available")
    vipsImage = pyvips.Image.new_from_file(path, access="sequential")
    return vipsImage.write_to_buffer(".png")


def loadPILImage(path):
    """
    Return a PIL.Image for `path`. If PIL can't decode it directly (e.g. JXL),
    fall back to pyvips to convert it in-memory to PNG bytes first.
    No temporary files are created.
    """
    try:
        img = Image.open(path)
        img.load()
        return img
    except (UnidentifiedImageError, OSError):
        pngBytes = loadImageAsPNGBytes(path)
        return Image.open(io.BytesIO(pngBytes))


def drawTitle(title, file, config):
    font = ImageFont.truetype(config["font"]["location"], config["font"]["size"])
    img = Image.new("RGBA", (config["size"]["width"], config["size"]["height"]), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    bbox = draw.textbbox((0, 0), title, font=font)
    w, h = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.text((15, 15), title, fill=config["font"]["color"], font=font)
    img.save(file)


def getTemplateFonts(svgTree, template):
    """
    Collect all font files referenced by the template's @font-face rules
    (TTF, OTF, WOFF and WOFF2) that exist on disk, so titles can be measured
    with the actual font instead of an estimate.
    """
    templateBase = os.path.dirname(template)
    fonts = []
    for styleElem in svgTree.findall(".//svg:style", namespaces):
        style = styleElem.text
        if style == "" or style is None:
            continue
        for urlMatch, url in re.findall(r"(url\s*\(\s*[\'\"]?(.*?)[\'\"]?\s*\))", style, re.S | re.M):
            if not re.search(r"\.(ttf|otf|woff2?)$", url, re.I):
                continue
            fontPath = os.path.normpath(os.path.join(templateBase, url))
            if os.path.isfile(fontPath) and fontPath not in fonts:
                fonts.append(fontPath)
    return fonts


def loadFontFile(path):
    """
    Return something PIL (FreeType) can load: TTF/OTF paths are passed through,
    WOFF/WOFF2 is converted to TTF in memory via fontTools (no temp files).
    """
    if re.search(r"\.(ttf|otf)$", path, re.I):
        return path
    from fontTools.ttLib import TTFont
    font = TTFont(path)
    font.flavor = None
    buffer = io.BytesIO()
    font.save(buffer)
    buffer.seek(0)
    return buffer


def getFontWeight(path):
    """Return the OS/2 usWeightClass of a font file, or None if unavailable."""
    try:
        from fontTools.ttLib import TTFont
        os2 = TTFont(path, lazy=True).get("OS/2")
        if os2 is not None:
            return int(os2.usWeightClass)
    except Exception as e:
        cprint(f"Can't read the weight of font '{path}': {e}", "yellow")
    return None


def pickMeasurementFont(fontPaths, fontWeight):
    """
    Pick the font file best matching the text element's font-weight.
    Falls back to the first candidate when no weight information is available.
    """
    if not fontPaths:
        return None
    if fontWeight is None:
        return fontPaths[0]
    best, bestDelta = None, None
    for path in fontPaths:
        weight = getFontWeight(path)
        if weight is None:
            continue
        delta = abs(weight - fontWeight)
        if bestDelta is None or delta < bestDelta:
            best, bestDelta = path, delta
    return best if best is not None else fontPaths[0]


def measureTitle(title, fontPath, fontSize):
    if fontPath is None:
        return None
    try:
        font = ImageFont.truetype(loadFontFile(fontPath), int(fontSize))
        draw = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
        return draw.textlength(title, font=font)
    except Exception as e:
        cprint(f"Can't measure title with font '{fontPath}': {e}", "yellow")
        return None


def fitTitleToBox(textElem, svgTree, template, config, title):
    """
    Shrink the font size of the template's text element until the title fits
    into the width of the 'textbox' shape (used via shape-inside), so long
    titles don't overflow. Scaling fonts is linear, so a single measurement
    at the template's font size is enough.
    textLength is only used as a last resort, when the title is still wider
    than the textbox at the minimum font size: it only ever compresses, so
    titles narrower than the textbox are never stretched.
    """
    style = textElem.get("style")
    sizeMatch = re.search(r"font-size:\s*([\d.]+)px", style or "")
    if not style or not sizeMatch or not title:
        return
    fontSize = float(sizeMatch.group(1))

    textboxes = svgTree.findall(".//*[@id = 'textbox']", namespaces)
    if len(textboxes) == 0 or textboxes[0].get("width") is None:
        cprint(f"No textbox with a width found in template '{template}', can't fit title", "yellow")
        return
    maxWidth = float(textboxes[0].get("width"))

    fontWeight = None
    weightMatch = re.search(r"font-weight:\s*(\d{1,3}|bold|normal)", style)
    if weightMatch:
        fontWeight = {"bold": 700, "normal": 400}.get(weightMatch.group(1))
        if fontWeight is None:
            fontWeight = int(weightMatch.group(1))

    fontPath = pickMeasurementFont(getTemplateFonts(svgTree, template), fontWeight)
    textWidth = measureTitle(title, fontPath, fontSize)
    if textWidth is None:
        textWidth = len(title) * fontSize * 0.55
        cprint("Using estimated title width", "yellow")

    if textWidth <= maxWidth:
        return

    minSize = float(config["svg"].get("minFontSize", 24))
    newSize = max(minSize, math.floor(fontSize * maxWidth / textWidth))
    if newSize >= fontSize:
        return
    textElem.set("style", re.sub(r"font-size:\s*[\d.]+px", "font-size:{:d}px".format(int(newSize)), style, count=1))
    cprint(f"Title '{title}' doesn't fit, shrinking font size to {int(newSize)}px", "yellow")

    # textLength can only shrink a text to the given width, so only use it when
    # the title is still wider than the textbox at the new font size (e.g. when
    # the size was clamped to the minimum) - narrower titles keep their natural
    # width instead of being stretched
    if textWidth * newSize / fontSize > maxWidth:
        textElem.set("textLength", str(int(maxWidth * 0.99)))
        textElem.set("lengthAdjust", "spacingAndGlyphs")
        cprint("Title is still wider than the textbox, compressing it with textLength", "yellow")


def drawSVG(title, post, lang, outFile, config):
    global namespaces
    path = str(post.path)
    template = config["svg"]["template"]
    templateBase = os.path.dirname(template)
    # Python has an incomplete XML implementation :( https://stackoverflow.com/questions/44282975/how-to-access-attribute-value-in-xml-containing-namespace-using-elementtree-in-p
    xlinkAttr = "{" + namespaces["xlink"] + "}" + "href"
    previewImg = getPreviewImg(config, post, lang)
    cprint(f"Rendering '{outFile}' from '{template}', preview '{previewImg}'", "yellow")

    svgTree = ET.parse(template)

    # Set paths relative to output dir
    for styleElem in svgTree.findall(".//svg:style", namespaces):
        style = styleElem.text
        if style == "" or style is None:
            cprint(f"No style in {template}", 'red')
            continue
        for urlMatch, url in re.findall(r"(url\s*\([\'\"]?(.*?)[\'\"]?\))", style, re.S | re.M):
            relLocation = os.path.normpath(os.path.join(templateBase, os.path.dirname(url)))
            targetPath = os.path.relpath(relLocation, os.path.dirname(outFile))
            newLocation = os.path.join(targetPath, os.path.basename(url))
            style = style.replace(urlMatch, "url('" + newLocation + "')")
        styleElem.text = style

    for linkElem in svgTree.findall(".//*[@xlink:href]", namespaces):
        link = linkElem.get(xlinkAttr)
        relLocation = os.path.normpath(os.path.join(templateBase, os.path.dirname(link)))
        targetPath = os.path.relpath(relLocation, os.path.dirname(outFile))
        newLocation = os.path.join(targetPath, os.path.basename(link))
        linkElem.set(xlinkAttr, newLocation)

    # Update image
    imageXPath = ".//*[@id = 'preview-image']"

    if previewImg is False:
        return
    if config["source"] == "post" and previewImg != "":
        previewImg = os.path.join(path, previewImg)

    previewElem = None

    if previewImg != "" and os.path.isfile(previewImg):
        if str(previewImg).lower().endswith(".jxl"):
            if pyvips is None:
                cprint("pyvips isn't installed, can't process JXL preview image, skipping!", "red")
                return
            cprint(
                f"Preview image '{previewImg}' is JXL, converting in-memory via pyvips (no temp files)",
                "yellow",
            )
            try:
                pngBytes = loadImageAsPNGBytes(previewImg)
            except Exception as e:
                cprint(f"Can't convert JXL image '{previewImg}' with pyvips: {e}", "red")
                return
            b64 = base64.b64encode(pngBytes).decode("ascii")
            previewSrc = f"data:image/png;base64,{b64}"
        else:
            previewSrc = os.path.join(
                os.path.relpath(os.path.dirname(previewImg), os.path.dirname(outFile)),
                os.path.basename(previewImg),
            )
        cprint("Setting @id='preview-image' to '{}'".format(previewImg), "yellow")
        if svgTree.findall(imageXPath, namespaces):
            previewElem = svgTree.findall(imageXPath, namespaces)[0]
            previewElem.set(xlinkAttr, previewSrc)
    elif "removeMissing" in config["svg"]:
        if config["svg"]["removeMissing"] == True:
            parents = svgTree.findall(imageXPath + "/..", namespaces)
            if len(parents) > 0:
                parent = parents[0]
                previewElem = svgTree.findall(imageXPath, namespaces)[0]
                parent.remove(previewElem)
                cprint(f"Removed reference to missing image '{previewImg}'", "yellow")
                previewElem = None
            else:
                cprint(
                    "Can't find parent for missing preview image from template '{}'".format(template),
                    "yellow",
                )

    else:
        cprint("Image '{}' dosn't exit, ignoring".format(previewImg), "red")

    if previewImg != "" and previewElem is not None and "scale" in config["svg"]:
        try:
            img = loadPILImage(previewImg)
        except FileNotFoundError:
            cprint(f"Can't find image file '{previewImg}', skipping!", "red")
            return
        except Image.DecompressionBombError:
            cprint(f"Can't load image file '{previewImg}' since it's to large, skipping!", "red")
            return
        except UnidentifiedImageError:
            cprint(f"Can't load image file '{previewImg} since the format isn't recognized', skipping!", "red")
            return
        imgWidth, imgHeight = img.size

        boxX = float(previewElem.get("x", 0))
        boxY = float(previewElem.get("y", 0))
        boxWidth = float(previewElem.get("width"))
        boxHeight = float(previewElem.get("height"))

        if config["svg"]["scale"] == "width":
            scale = boxWidth / imgWidth
        elif config["svg"]["scale"] == "height":
            scale = boxHeight / imgHeight
        else:
            scale = None

        if scale is not None:
            scaledWidth = imgWidth * scale
            scaledHeight = imgHeight * scale
            previewElem.set("x", str(boxX + (boxWidth - scaledWidth) / 2))
            previewElem.set("y", str(boxY + (boxHeight - scaledHeight) / 2))
            previewElem.set("width", str(scaledWidth))
            previewElem.set("height", str(scaledHeight))

    # Update text
    textElem = svgTree.findall(".//*[@id = 'text-container']", namespaces)[0]
    fitTitleToBox(textElem, svgTree, template, config, title)
    textElem.text = title

    cprint("Writing {}".format(outFile), "green")
    svgTree.write(outFile)


def drawPNG(title, file, config):
    drawTitle(title, file, config)


def getMetadataParam(metadata, name):
    """Look up a metadata key, preferring the `params` section (matching the old flattening behavior)."""
    if isinstance(metadata.get("params"), dict) and name in metadata["params"]:
        return metadata["params"][name]
    return metadata.get(name)


def getPreviewImg(config, post, lang):
    path = str(post.path)
    if config["source"] == "file" or config["source"] == "image":
        return os.path.join(path, config["image"])
    elif config["source"] == "overlay":
        return ""
    elif config["source"] == "post":
        metadata = post.getMetadata(lang)
        preview = getMetadataParam(metadata, "preview")
        if preview is not None:
            if isinstance(preview, dict) and "image" in preview:
                preview = preview["image"]
            cprint(f"Using {preview} as preview", 'yellow')
            if "." in preview:
                return preview
        preview = getMetadataParam(metadata, "cover")
        if preview is not None:
            if isinstance(preview, list) and preview[0]:
                preview = preview[0]
            cprint(f"Using {preview} as preview", 'yellow')
            return preview
        resources = metadata.get("resources")
        if resources is not None:
            preview = resources
            if isinstance(preview, list) and "src" in preview[0]:
                preview = preview[0]["src"]
            cprint(f"Using {preview} as preview", 'yellow')
            return preview

        else:
            return ""
    else:
        cprint("Unknown source type: '{}'".format(config["source"]), "red")
        return False


if sys.version_info[0] < 3 or sys.version_info[1] < 13:
    raise Exception("Must be using Python 3.13")

try:
    siteConfig = Config(".")
except Exception as e:
    cprint(f"Can't load the site config: {e}", "red")
    exit(1)
config = siteConfig.config.get("params", {}).get("preview")
if config is None:
    cprint("Preview is not configured!", "red")
    exit(0)

content = Content(siteConfig.contentDir(), config=siteConfig)
for post in content.posts:
    # Skip language variants sharing the same (unsuffixed) file
    processedFiles = set()
    for lang, contentFile in post.files.items():
        if contentFile in processedFiles:
            continue
        processedFiles.add(contentFile)
        cprint("Processing " + contentFile, "green")
        metadata = post.getMetadata(lang)
        if not "title" in metadata:
            cprint("No title in " + contentFile + ", setting empty string.", "red")
            metadata["title"] = ""
        outputFileSuffix = config["outputPrefix"]
        if lang:
            outputFileSuffix += "." + lang
        if config["format"] == "svg":
            output = os.path.join(str(post.path), outputFileSuffix + ".svg")
            drawSVG(metadata["title"], post, lang, output, config)
        elif config["format"] == "png":
            output = os.path.join(str(post.path), outputFileSuffix + ".png")
            drawPNG(metadata["title"], output, config)
        else:
            cprint("Can' process " + contentFile + ", no format set", "red")
