# PlatformIO pre-build script: MFRC522 1.4.9 compares a pointer with 0
# ("backLen > 0"), which current GCC rejects. Replace it with a null check.
from pathlib import Path

Import("env")  # noqa: F821 (provided by PlatformIO)

libdeps = Path(env.subst("$PROJECT_LIBDEPS_DIR")) / env.subst("$PIOENV")  # noqa: F821
for src in libdeps.glob("MFRC522*/src/MFRC522Extended.cpp"):
	text = src.read_text()
	fixed = text.replace("(backLen > 0)", "(backLen != nullptr)")
	if fixed != text:
		src.write_text(fixed)
		print(f"patched {src}")
