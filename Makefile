VERSION ?= $(shell git describe --tags --dirty --always 2>/dev/null | sed 's/^v//' | tr '_' '-')
ifeq ($(VERSION),)
VERSION = 1.0.0
endif

.PHONY: deb clean

deb:
	@echo "Gerando pacote .deb com versão $(VERSION)..."
	VERSION="$(VERSION)" ./build_deb.sh

clean:
	rm -f instarller_*.deb
	rm -rf deb_build
