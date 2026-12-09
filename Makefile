CXX ?= g++
CXXFLAGS ?= -O2 -std=c++17 -Wall -Wextra -Wpedantic

.PHONY: all test benchmark clean
all: telemetry
telemetry: src/main.cpp
	$(CXX) $(CXXFLAGS) $< -o $@
test: telemetry
	python3 tests/test_telemetry.py
benchmark: telemetry
	python3 scripts/benchmark.py
clean:
	rm -f telemetry
