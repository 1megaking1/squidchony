# Host tests for the firmware's portable code.
#   make -C tests/host        build and run everything
FW := ../../firmware/squidchrony
CXX ?= g++
CXXFLAGS ?= -O2 -std=c++17 -Wall -Wextra -Wno-unused-parameter

.PHONY: test clean
test: test_dsp test_app test_lights test_screens replay preview
	./test_app
	./test_lights
	./test_screens
	./test_dsp

test_dsp: test_dsp.cpp $(FW)/dsp.cpp $(FW)/dsp.h $(FW)/fir_coeffs.h
	$(CXX) $(CXXFLAGS) -DDSP_DEBUG -I$(FW) -o $@ test_dsp.cpp $(FW)/dsp.cpp

test_app: test_app.cpp $(FW)/settings.cpp $(FW)/settings.h $(FW)/shotlog.cpp $(FW)/shotlog.h $(FW)/power.cpp $(FW)/power.h $(FW)/dsp.h
	$(CXX) $(CXXFLAGS) -I$(FW) -o $@ test_app.cpp $(FW)/settings.cpp $(FW)/shotlog.cpp $(FW)/power.cpp

# The button lights: what the colors mean, and the real pin code against a model of the two kinds of button.
test_lights: test_lights.cpp $(addprefix $(FW)/,lights.cpp lights.h controls.cpp controls.h config.h) $(wildcard fake/*.h fake/*/*.h)
	$(CXX) $(CXXFLAGS) -Ifake -I$(FW) -o $@ test_lights.cpp $(FW)/lights.cpp $(FW)/controls.cpp

SCREEN := $(addprefix $(FW)/,screens.cpp gfx.cpp pet.cpp art.cpp)
SCREEN_H := $(addprefix $(FW)/,screens.h gfx.h pet.h art.h)

test_screens: test_screens.cpp $(SCREEN) $(SCREEN_H) $(FW)/settings.cpp $(FW)/settings.h
	$(CXX) $(CXXFLAGS) -Wno-format-truncation -I$(FW) -o $@ test_screens.cpp $(SCREEN) $(FW)/settings.cpp

# Draws the chrono's screens as pictures: ./preview DIR
preview: preview.cpp $(SCREEN) $(SCREEN_H)
	$(CXX) $(CXXFLAGS) -Wno-format-truncation -I$(FW) -o $@ preview.cpp $(SCREEN)

# Replays a recorded shot (the phone's "Last shot (WAV)") through the firmware's processing.
replay: replay.cpp $(FW)/dsp.cpp $(FW)/dsp.h $(FW)/settings.cpp $(FW)/settings.h $(FW)/power.cpp $(FW)/power.h
	$(CXX) $(CXXFLAGS) -I$(FW) -o $@ replay.cpp $(FW)/dsp.cpp $(FW)/settings.cpp $(FW)/power.cpp

clean:
	rm -f test_dsp test_app test_lights test_screens replay preview
