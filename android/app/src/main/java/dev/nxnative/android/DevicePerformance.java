package dev.nxnative.android;

import android.app.Activity;
import android.content.Context;
import android.os.Build;

/**
 * Device-level sustained-performance request, separate from GraphicsMode.
 *
 * Android/OEMs may ignore this request or apply their own thermal policy. It does not
 * overclock the CPU/GPU, change global system power mode, or alter graphics settings.
 */
final class DevicePerformance {
    private DevicePerformance() {}

    static final int BALANCE = 0;
    static final int PERFORMANCE = 1;
    static final String KEY = "device_performance_mode";
    static final String[] NAMES = {"Balance", "Performance"};

    static int current(Context c) {
        int mode = Prefs.of(c).getInt(KEY, BALANCE);
        return mode == PERFORMANCE ? PERFORMANCE : BALANCE;
    }

    static String summary(Context c) {
        return NAMES[current(c)] + " · device performance";
    }

    static void apply(Activity activity) {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.N) return;
        try {
            activity.getWindow().setSustainedPerformanceMode(current(activity) == PERFORMANCE);
        } catch (RuntimeException ignored) {
            // Unsupported vendor implementation: keep the selected preference without crashing.
        }
    }

    static void set(Context c, int mode) {
        if (mode != BALANCE && mode != PERFORMANCE) return;
        Prefs.of(c).edit().putInt(KEY, mode).commit();
    }
}
