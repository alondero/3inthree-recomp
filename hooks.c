#include "runtime.h"

enum {
    GAME_GLOBALS_FROM_A5 = -4750,
    RESULT_IN_GLOBALS = 8,
    BOX_STRINGS_IN_GLOBALS = 11222,
    BOX_STRING_SIZE = 102,
    BOX_LOCALS = 0x7C,
    MOST_LINES = 8,
    MOST_BUTTONS = 3,
    NOTE_ALERT = 1,
};

void t_FlushVol(uint32_t op);

static uint32_t box_string(int index) { return RD32(A(5) + GAME_GLOBALS_FROM_A5) + BOX_STRINGS_IN_GLOBALS + index * BOX_STRING_SIZE; }

static void continue_with_original_box(void) {
    const uint32_t saved[] = {A(4), A(3), D(7), D(6), D(5), D(4), D(3)};
    PUSH32(A(6));
    A(6) = A(7);
    A(7) -= BOX_LOCALS;
    for (size_t i = 0; i < sizeof saved / sizeof saved[0]; i++) PUSH32(saved[i]);
    cpu.z = 0;
}

static void t_AskInBox(uint32_t op) {
    (void)op;
    enum { DEFAULT_AT = 4, BUTTONS_AT = 6, LINES_AT = 8, ARGUMENT_BYTES = 6 };
    int lines = (int16_t)RD16(A(7) + LINES_AT), buttons = (int16_t)RD16(A(7) + BUTTONS_AT), fallback = (int16_t)RD16(A(7) + DEFAULT_AT);
    if (!plat_draws_dialogs() || lines < 1 || lines > MOST_LINES || buttons < 1 || buttons > MOST_BUTTONS) {
        continue_with_original_box();
        return;
    }
    char text[MOST_LINES * (BOX_STRING_SIZE + 1)] = "", names[MOST_BUTTONS][BOX_STRING_SIZE];
    const char *labels[MOST_BUTTONS];
    size_t used = 0;
    for (int i = 1; i <= lines; i++) {
        char line[BOX_STRING_SIZE];
        pstr_to_c(box_string(i), line, sizeof line);
        used += (size_t)snprintf(text + used, sizeof text - used, "%s%s", i > 1 ? "\n" : "", line);
    }
    for (int i = 0; i < buttons; i++) {
        pstr_to_c(box_string(lines + 1 + i), names[i], sizeof names[i]);
        labels[i] = names[i];
    }
    int answer = plat_alert(NOTE_ALERT, rt_game.name, text, labels, buttons, fallback >= 1 && fallback <= buttons ? fallback : 1);
    WR16(RD32(A(5) + GAME_GLOBALS_FROM_A5) + RESULT_IN_GLOBALS, (uint16_t)answer);
    plat_flush_events();
    uint32_t caller = RD32(A(7));
    A(7) += ARGUMENT_BYTES;
    WR32(A(7), caller);
    cpu.z = 1;
}

static void t_FlushVolAfterSaving(uint32_t op) {
    t_FlushVol(op);
    if (!(uint16_t)D(0)) plat_toast("Game saved");
}

void three_in_three_init(void) {
    trap_register(0xABF0, t_AskInBox);
    trap_register(0xA013, t_FlushVolAfterSaving);
}
