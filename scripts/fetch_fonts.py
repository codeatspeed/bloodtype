"""Downloads two open fonts to patch, with their licences, into fonts/: JetBrains Mono and Inter. Any .ttf whose licence
allows changes does as well. With --site it also gets those of the site's custom lists, from Google Fonts."""
import hashlib
import io
import pathlib
import sys
import urllib.request
import zipfile

FONTS = pathlib.Path(__file__).resolve().parent.parent / "fonts"
SOURCES = [
    ("JetBrainsMono", "https://github.com/JetBrains/JetBrainsMono/releases/download/v2.304/JetBrainsMono-2.304.zip", "fonts/ttf/JetBrainsMono-Regular.ttf", "OFL.txt",
     "a0bf60ef0f83c5ed4d7a75d45838548b1f6873372dfac88f71804491898d138f"),
    ("Inter", "https://github.com/rsms/inter/releases/download/v4.1/Inter-4.1.zip", "extras/ttf/Inter-Regular.ttf", "LICENSE.txt",
     "40d692fce188e4471e2b3cba937be967878f631ad3ebbbdcd587687c7ebe0c82"),
]
GOOGLE = "https://raw.githubusercontent.com/google/fonts/d50d12f162efc7bde4ce60f64b03949c56c9f317/ofl/"
SITE = [
    ("HankenGrotesk", "hankengrotesk/HankenGrotesk%5Bwght%5D.ttf", "813b3f8fa0965405669a89b38e51bbefd95eef6b8e20d1cb2d8c10cce062662f"),
    ("Onest", "onest/Onest%5Bwght%5D.ttf", "966c5c29b4755da84b6854d5c21dd4eaa2420225d0e9874de602de176d4a9f31"),
    ("GeistMono", "geistmono/GeistMono%5Bwght%5D.ttf", "d00e590b8eb3a59acc329b2d044fd143ae935090b7da33199ebee27cc7de8196"),
    ("Gabarito", "gabarito/Gabarito%5Bwght%5D.ttf", "8650e2bd7747f7d74619fd7aecbcb0309e6f37b7964024f3fb15ae4833b67ca5"),
]


def checked(data, digest, font):
    if hashlib.sha256(data).hexdigest() != digest:
        sys.exit(f"fonts: {font} is not the file that was expected")
    return data


def main():
    FONTS.mkdir(exist_ok=True)
    for name, url, font, licence, digest in SOURCES:
        path = FONTS / f"{name}-Regular.ttf"
        if path.exists() and (FONTS / f"OFL-{name}.txt").exists():
            continue
        print(f"fonts: downloading {name}")
        with urllib.request.urlopen(url, timeout=120) as reply, zipfile.ZipFile(io.BytesIO(reply.read())) as bundle:
            path.write_bytes(checked(bundle.read(font), digest, font))
            (FONTS / f"OFL-{name}.txt").write_bytes(bundle.read(licence))
    for name, font, digest in SITE if "--site" in sys.argv else ():
        for path, file in ((FONTS / f"{name}-Regular.ttf", font), (FONTS / f"OFL-{name}.txt", font.split("/")[0] + "/OFL.txt")):
            if not path.exists():
                print(f"fonts: downloading {path.name}")
                with urllib.request.urlopen(GOOGLE + file, timeout=120) as reply:
                    path.write_bytes(checked(reply.read(), digest, font) if path.suffix == ".ttf" else reply.read())


if __name__ == "__main__":
    main()
