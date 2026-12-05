package dev.nxnative.android;

import android.content.Context;

/**
 * Global graphics presets. These change only the launcher's defaults; a game's own saved
 * settings and profile recommendations continue to take precedence in their existing readers.
 */
final class GraphicsMode {
    private GraphicsMode() {}

    static final String KEY = "graphics_mode";
    static final int PERFORMANCE = 0, BALANCE = 1, COMPATIBILITY = 2;
    static final String[] NAMES = {"Performance", "Balance", "Compatibility"};

    static int current(Context c) {
        int value = Prefs.of(c).getInt(KEY, BALANCE);
        return value >= PERFORMANCE && value <= COMPATIBILITY ? value : BALANCE;
    }

    static String summary(Context c) {
        return NAMES[current(c)] + " · global defaults";
    }

    /**
     * Apply conservative defaults only. Per-game values are not erased or rewritten.
     * Performance reduces render scale and uses the lightest scaler; Balance uses the
     * app's normal defaults; Compatibility disables dynamic resolution and uses bilinear
     * scaling to avoid optional shader paths.
     */
    static void apply(Context c, int mode) {
        if (mode < PERFORMANCE || mode > COMPATIBILITY) return;
        switch (mode) {
            case PERFORMANCE:
                ResScale.global(c, 3);                 // 0.75x
                Prefs.drsDefault(c, 6);                // 30–100%, more headroom under load
                GameUpscaler.modeDefault(c, 0);        // nearest neighbour
                break;
            case BALANCE:
                ResScale.global(c, ResScale.ONE);      // game's own render scale
                Prefs.drsDefault(c, Prefs.DRS_DEFAULT);
                GameUpscaler.modeDefault(c, GameUpscaler.MODE_DEFAULT);
                break;
            case COMPATIBILITY:
                ResScale.global(c, ResScale.ONE);
                Prefs.drsDefault(c, 0);                // off
                GameUpscaler.modeDefault(c, 1);        // bilinear
                break;
            default:
                return;
        }
        Prefs.of(c).edit().putInt(KEY, mode).commit();
    }
}
