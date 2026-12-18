package dev.peanuts.build;

import android.app.Activity;
import android.content.Intent;
import android.graphics.Color;
import android.view.Gravity;
import android.widget.Button;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.ProgressBar;
import android.widget.TextView;

import java.io.File;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.util.List;

/** Internal preparation mode of the non-exported GameActivity; never a normal play session. */
public final class ShaderCapture {
    private static final String DIR = "pn_capture_dir", SAVE = "pn_capture_save", KEYS = "pn_capture_keys", ATTEMPT = "pn_capture_attempt";
    private ShaderCapture() {}

    static Intent intent(android.content.Context c, String title, File game, File pack, File dir, File save, String keys, String attemptId) {
        return new Intent().setClassName(c.getPackageName(), "dev.nxnative.android.GameActivity")
                .putExtra("title_id", title).putExtra("name", game.getName()).putExtra("game", game.getPath())
                .putExtra("pack", pack.getPath()).putExtra(DIR, dir.getPath()).putExtra(SAVE, save.getPath()).putExtra(KEYS, keys == null ? "" : keys).putExtra(ATTEMPT, attemptId)
                .putExtra("no_pause", true).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_NO_ANIMATION);
    }

    /** A partial or complete capture marker must never fall through into ordinary gameplay. */
    public static boolean requested(Activity a) {
        return requested(a.getIntent());
    }

    private static boolean requested(Intent i) {
        return i != null && (i.hasExtra(DIR) || i.hasExtra(ATTEMPT));
    }

    public static boolean active(Activity a) {
        Intent i = a.getIntent();
        if (!i.hasExtra(DIR) || !i.hasExtra(ATTEMPT)) return false;
        try { CaptureAttempt.open(new File(i.getStringExtra(DIR)), i.getStringExtra(ATTEMPT)); return true; }
        catch (IOException e) { android.util.Log.w("peanuts.build", "stale capture intent: " + e); return false; }
    }

    /** Handles a singleTask delivery without replacing an unrelated live game with a capture. */
    public static boolean onNewIntent(Activity activity, Intent incoming) {
        if (!requested(incoming)) return false;
        if (!incoming.hasExtra(DIR) || !incoming.hasExtra(ATTEMPT)) {
            android.util.Log.w("peanuts.build", "rejected incomplete capture intent");
            return true;
        }
        String incomingId = incoming.getStringExtra(ATTEMPT);
        if (active(activity) && incomingId != null
                && incomingId.equals(activity.getIntent().getStringExtra(ATTEMPT))) {
            activity.setIntent(incoming);
            return true;
        }
        try {
            CaptureAttempt.open(new File(incoming.getStringExtra(DIR)), incomingId)
                    .activityFailed("A game Activity was already active; capture launch was rejected.");
        } catch (IOException e) {
            android.util.Log.w("peanuts.build", "cannot reject stale capture intent: " + e);
        }
        return true;
    }

    public static void started(Activity a) {
        if (!active(a)) return;
        try { int pid = android.os.Process.myPid(); attempt(a).activityStarted(pid, CaptureAttempt.readProcessStartTicks(pid)); }
        catch (IOException e) { android.util.Log.w("peanuts.build", "capture acknowledgement: " + e); }
    }

    private static CaptureAttempt attempt(Activity a) throws IOException {
        Intent i = a.getIntent();
        return CaptureAttempt.open(new File(i.getStringExtra(DIR)), i.getStringExtra(ATTEMPT));
    }

    public static File exitRecord(Activity a) throws IOException {
        if (!active(a)) return null;
        return new File(attempt(a).directory(), "native-exit.txt");
    }

    public static File save(Activity a) throws IOException {
        if (!active(a)) return null;
        File save = new File(a.getIntent().getStringExtra(SAVE));
        if (!save.isDirectory() && !save.mkdirs()) throw new IOException("Finishing graphics setup could not make its folder.");
        return save;
    }

    public static void environment(Activity a, List<String> env) {
        if (!active(a)) return;
        // A preparation boot gets no player's save, companion or sound, and no scripted input but the profile's own capture_keys.
        // PEANUTS: use the host's single default account; a multi-user selector would wait for input during Build.
        env.removeIf(s -> s.startsWith("DM_KEYS=") || s.startsWith("DM_SAVE=") || s.startsWith("DM_GLSLC_CAPTURE=")
                || s.startsWith("DM_AUDIO=") || s.startsWith("PN_COMPANION=")
                || s.startsWith("DM_USERS=") || s.startsWith("DM_USER=")
                || s.startsWith("NX_EXIT_RECORD="));
        env.add("DM_SAVE=" + a.getIntent().getStringExtra(SAVE));
        env.add("DM_GLSLC_CAPTURE=" + a.getIntent().getStringExtra(DIR));
        env.add("DM_AUDIO=0");
        env.add("PN_COMPANION=off");
        try { env.add("NX_EXIT_RECORD=" + exitRecord(a).getPath()); }
        catch (IOException e) { android.util.Log.w("peanuts.build", "capture native exit record: " + e); }
        // The empty save can leave a game on a first-run screen that waits for a button (issue #111): the profile's presses get it past
        String keys = a.getIntent().getStringExtra(KEYS);
        if (keys != null && !keys.isEmpty()) env.add("DM_KEYS=" + keys);
    }

    /** Keep the rendering surface alive underneath an opaque preparation screen. */
    public static void cover(Activity a, FrameLayout root) {
        if (!active(a)) return;
        LinearLayout box = new LinearLayout(a);
        box.setOrientation(LinearLayout.VERTICAL);
        box.setGravity(Gravity.CENTER);
        box.setBackgroundColor(0xff101714);
        box.setClickable(true);
        box.addView(new ProgressBar(a));
        TextView text = new TextView(a);
        text.setText("Finishing graphics setup\n\nThis step finishes automatically.");
        text.setGravity(Gravity.CENTER);
        text.setTextColor(Color.WHITE);
        text.setTextSize(20);
        int pad = Math.round(24 * a.getResources().getDisplayMetrics().density);
        text.setPadding(pad, pad, pad, pad);
        box.addView(text);
        Button cancel = new Button(a);
        cancel.setText("Cancel");
        cancel.setOnClickListener(v -> cancel(a));
        box.addView(cancel, new LinearLayout.LayoutParams(LinearLayout.LayoutParams.WRAP_CONTENT, LinearLayout.LayoutParams.WRAP_CONTENT));
        root.addView(box, new FrameLayout.LayoutParams(-1, -1));
    }

    public static void cancel(Activity a) {
        a.startService(new Intent(a, BuildService.class).setAction(BuildService.ACTION_CANCEL));
    }

    public static void failure(Activity a, String why) {
        try {
            attempt(a).activityFailed(why);
        } catch (IOException e) { android.util.Log.w("peanuts.build", "capture error: " + e); }
    }

}
