// Stands in for the Pico SDK's pin functions (test_lights.cpp has the model behind them).
#pragma once
#include <Arduino.h>

enum gpio_drive_strength { GPIO_DRIVE_STRENGTH_12MA = 3 };
void gpio_init(uint pin);
void gpio_set_dir(uint pin, bool out);
void gpio_put(uint pin, bool value);
bool gpio_get(uint pin);
void gpio_pull_down(uint pin);
void gpio_disable_pulls(uint pin);
void gpio_set_input_enabled(uint pin, bool enabled);
void gpio_set_drive_strength(uint pin, enum gpio_drive_strength drive);
