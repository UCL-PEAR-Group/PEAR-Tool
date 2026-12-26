CXX ?= g++
CXXFLAGS ?= -O2 -Wall -Wextra -Wpedantic -Werror
PYTHON ?= python3
PROGRAMS = build/motion build/elastic build/pipe

.PHONY: all test
all: $(PROGRAMS) build/compiler.txt
build/compiler.txt: $(PROGRAMS)
	$(CXX) --version > $@
	@echo "$(CXX) $(CXXFLAGS) -std=c++20" >> $@
build/%: %.cpp Makefile
	mkdir -p build
	$(CXX) $(CXXFLAGS) -std=c++20 $< -o $@
test: all
	node motion.test.cjs "$(abspath build/motion)"
	node ../valves/case30.test.cjs --sample > build/test-case.json
	cmp build/test-case.json example.json
	$(PYTHON) -B test_run.py

# Interactive assembly preview. The independent CLI kernels do not need Qt.
build/assembly.so: desktop/assembly.cpp desktop/drive.hpp Makefile
	mkdir -p build
	$(CXX) $(CXXFLAGS) -std=c++20 -pthread -fPIC -shared $< -o $@
build/mesh.so: desktop/mesh.cpp Makefile
	mkdir -p build
	$(CXX) $(CXXFLAGS) -std=c++20 -fPIC -shared $< -o $@
