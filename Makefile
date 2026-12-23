LIBDIR := lib
INDEX_FORMAT := md
TEXT_PAGINATION := true
DEFAULT_BRANCH := main
DRAFT := draft-haynes-nfsv4-flexfiles-v2-requirements

include $(LIBDIR)/main.mk

$(LIBDIR)/main.mk:
	git clone -q --depth 10 -b main \
	  https://github.com/martinthomson/i-d-template $(LIBDIR)

.PHONY: ci check-source xdr
ci: all check-source xdr

check-source:
	python3 tools/check-source.py $(DRAFT).md

xdr: $(DRAFT).x

$(DRAFT).x: $(DRAFT).md
	python3 -c 'import re; from pathlib import Path; print("\n".join(re.sub(r"^\s*/// ?", "", line) for line in Path("$<").read_text().splitlines() if re.match(r"^\s*///", line)))' > $@
