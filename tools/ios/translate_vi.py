#!/usr/bin/env python3
"""Machine-translates strings missing from vi.lproj. Existing lines are kept."""
import pathlib, re, time
from deep_translator import GoogleTranslator

BASE = pathlib.Path("assets/apple/Base.lproj/Localizable.strings")
VI = pathlib.Path("assets/apple/vi.lproj/Localizable.strings")
PAIR = re.compile(r'^"((?:[^"\\]|\\.)*)" = "((?:[^"\\]|\\.)*)";$', re.M)
# Format specifiers and product names must survive translation.
KEEP = re.compile(r"%(?:\d+\$)?[-+ #0]*\d*(?:\.\d+)?(?:ll|l|z)?[@dDiuxXfsc%]|\n|XeniOS|"
                  r"StikDebug|StikJIT|LocalDevVPN|LiveContainer|SideStore|AltStore|Xbox|JIT")

done = dict(PAIR.findall(VI.read_text("utf-8")))
tr = GoogleTranslator(source="en", target="vi")
failed = 0
for i, (key, _) in enumerate(PAIR.findall(BASE.read_text("utf-8"))):
    if key in done:
        continue
    text = key.replace("\\n", "\n").replace('\\"', '"').replace("\\\\", "\\")
    held = []
    masked = KEEP.sub(lambda m: held.append(m[0]) or f"⟦{len(held) - 1}⟧", text)
    try:
        out = tr.translate(masked) or masked
        found = sorted(int(n) for n in re.findall(r"⟦\s*(\d+)\s*⟧", out))
        if found != list(range(len(held))):
            raise ValueError("placeholder lost")
        out = re.sub(r"⟦\s*(\d+)\s*⟧", lambda m: held[int(m[1])], out)
        # Unnumbered specifiers must stay in their original order.
        spec = r"%(?:\d+\$)?[^ %]*?[@dDiuxXfsc]"
        if not re.search(r"%\d+\$", text) and re.findall(spec, out) != re.findall(spec, text):
            raise ValueError("specifier order")
        done[key] = out.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
    except Exception as error:  # stays English
        failed += 1
        print("skip:", key[:60], error)
    if i % 100 == 99:
        time.sleep(2)
VI.write_text("".join(f'"{k}" = "{v}";\n' for k, v in done.items()), "utf-8")
print(f"{len(done)} translated, {failed} left in English")
