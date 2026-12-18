package dev.peanuts.build;

import android.app.ActivityManager;
import android.content.Context;
import android.content.Intent;
import android.os.SystemClock;
import android.util.Log;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.io.File;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.util.ArrayList;
import java.util.List;

/**
 * Shaders a game compiles at run time with its own GLSLC (Fire Emblem: Three Houses: nine built-in 2D/text shaders at boot; Turrican) are in no game file, so a
 * pack made from the files alone lacks them: the job finishes (Try anyway) with "shaders_missing" [n, total] and the host skips their draws (black panels, no
 * text). The Mac's NSP script boots the game once with DM_GLSLC_CAPTURE to collect them (dm/host/hle_glslc.c, dm/games/README.md); this does the same on the
 * phone, inside Build, after Prepare:
 * <ol>
 * <li>the non-exported GameActivity starts in internal preparation mode, with an opaque progress screen, isolated save data, no input, sound or companion;</li>
 * <li>its boot is watched until the folder holds the missing count of .glslc files (or {@link #CAPTURE_MS} pass), then the ":game" process is ended;</li>
 * <li>&lt;work&gt;/ondevice/env.txt gets the same line for the packer's tools (PackService reads it; shader_split.py reads DM_GLSLC_CAPTURE), the job's split, shaders
 *     and pack steps are set back to pending, and Prepare resumes it: the split finds the captured outputs, the shaders step keeps the library's translated shaders
 *     (DMSH_VK_DELTA_FROM) and translates the new ones, the pack is written again.</li>
 * </ol>
 * The whole step is skipped when nothing is missing, or when the capture folder already holds enough files (a second Build only re-runs the job).
 */
final class RuntimeShaders {
    private static final String TAG = Prepare.TAG;
    private static final String ENV = "DM_GLSLC_CAPTURE";
    /** How long the game may run for its boot-time compiles (they come within seconds of the first frame) */
    private static final long CAPTURE_MS = 150_000;
    private static final long START_MS = 30_000;

    private final Context c;

    RuntimeShaders(Context c) { this.c = c.getApplicationContext(); }

    /** The missing count from the job file, 0 when the job lacks the line or nothing is missing */
    static int missing(File jobFile) {
        try {
            JSONObject o = new JSONObject(new String(Files.readAllBytes(jobFile.toPath()), StandardCharsets.UTF_8));
            JSONArray a = o.optJSONArray("shaders_missing");
            return a == null || a.length() < 1 ? 0 : a.optInt(0);
        } catch (IOException | JSONException e) {
            return 0;
        }
    }

    /**
     * {shaders that did not translate or validate, total shaders} from the job file ("shaders_failed", written by the shaders step), {0, 0} when the job lacks the
     * line or every shader was built. With Try anyway (pressed for the player, AutoRelax) the library is written without them and the build still ends as ready
     */
    static long[] failed(File jobFile) {
        try {
            JSONObject o = new JSONObject(new String(Files.readAllBytes(jobFile.toPath()), StandardCharsets.UTF_8));
            JSONArray a = o.optJSONArray("shaders_failed");
            return a == null || a.length() < 2 ? new long[] {0, 0} : new long[] {a.optLong(0), a.optLong(1)};
        } catch (IOException | JSONException e) {
            return new long[] {0, 0};
        }
    }

    /**
     * Whether the title compiles shaders at run time at all: its profile's shader_map.tsv (in the APK's tools.zip, or its build kit: Kits.tables) names GLSLC run-time
     * sources (/glslc_capture/ paths, dm/games/README.md). A pack can miss shaders for other reasons (a game version the map was not made from: Mario Kart 8 Deluxe's 135),
     * and those no game run can capture
     */
    static boolean provisionalRuntimeExpected(Context c, String titleId) throws IOException {
        return RuntimeShaderMap.provisionalRuntimeExpected(Kits.tables(c, titleId), titleId);
    }

    /**
     * Allows the experimental L.A. Noire capture only when the prepared pack records
     * the base v0 module Build IDs and points at its existing RomFS. The .android.key
     * files are rewriter cache hashes, NOT NSO Build IDs.
     */
    static boolean profileMatchesDump(Context c, String titleId, File dump, File jobFile) throws IOException {
        if (!"0100830004FB6000".equalsIgnoreCase(titleId) || dump == null || !dump.exists()
                || jobFile == null || !jobFile.isFile()) return false;
        try {
            JSONObject job = new JSONObject(new String(Files.readAllBytes(jobFile.toPath()), StandardCharsets.UTF_8));
            if (job.optLong("version", -1) != 0) return false;
            File pack = new File(job.optString("pack", ""));
            File manifest = new File(pack, "pack.tsv");
            if (!pack.isDirectory() || !manifest.isFile()) return false;

            JSONObject expected = new JSONObject();
            String gameName = "dm/games/" + titleId + "/game.tsv";
            try (java.util.zip.ZipInputStream zip = new java.util.zip.ZipInputStream(Kits.tables(c, titleId))) {
                for (java.util.zip.ZipEntry e; (e = zip.getNextEntry()) != null; ) {
                    if (!gameName.equals(e.getName())) continue;
                    java.io.BufferedReader reader = new java.io.BufferedReader(new java.io.InputStreamReader(zip, StandardCharsets.UTF_8));
                    for (String line; (line = reader.readLine()) != null; ) {
                        if (!line.startsWith("build\t")) continue;
                        String[] fields = line.split("\\t");
                        if (fields.length < 4 || !"v0".equals(fields[1])) continue;
                        for (int i = 3; i < fields.length; i++) {
                            String[] pair = fields[i].split("=", 2);
                            if (pair.length == 2) expected.put(pair[0], pair[1]);
                        }
                    }
                    break;
                }
            }

            String packTitle = "", packVersion = "", romfsPath = "";
            JSONObject actual = new JSONObject();
            for (String line : Files.readAllLines(manifest.toPath(), StandardCharsets.UTF_8)) {
                String[] fields = line.split("\\t", 2);
                if (fields.length != 2) continue;
                if ("title_id".equals(fields[0])) packTitle = fields[1];
                else if ("version".equals(fields[0])) packVersion = fields[1];
                else if ("romfs".equals(fields[0])) romfsPath = fields[1];
                else if ("build".equals(fields[0])) {
                    String[] pair = fields[1].split("=", 2);
                    if (pair.length == 2) actual.put(pair[0], pair[1]);
                }
            }
            if (!titleId.equalsIgnoreCase(packTitle) || !"0".equals(packVersion) || romfsPath.isEmpty()) return false;
            if (dump.isDirectory()) {
                File root = dump.getCanonicalFile();
                File romfs = new File(root, romfsPath).getCanonicalFile();
                if (!romfs.isDirectory() || !romfs.toPath().startsWith(root.toPath())) return false;
            } else {
                // NUP dumps use a virtual "<file>.nup:base/..." path in pack.tsv; the
                // packer has already opened that package and only writes this manifest
                // after the selected base RomFS has been accepted.
                if (!romfsPath.startsWith(dump.getName() + ":base/")) return false;
            }

            JSONArray modules = job.optJSONArray("code_modules");
            if (modules == null || modules.length() != 5) return false;
            java.util.Set<String> seen = new java.util.HashSet<>();
            for (int i = 0; i < modules.length(); i++) {
                String module = modules.optString(i);
                String id = expected.optString(module, "");
                if (id.length() != 32 || !id.matches("[0-9a-fA-F]{32}")
                        || !id.equalsIgnoreCase(actual.optString(module, "")) || !seen.add(module)) return false;
            }
            for (String module : new String[] {"main", "sdk", "subsdk0", "subsdk1", "subsdk2"})
                if (!seen.contains(module)) return false;
            return true;
        } catch (JSONException | RuntimeException e) {
            throw new IOException("Cannot verify the L.A. Noire v0 capture build identity: " + e.getMessage(), e);
        }
    }

    static boolean compilesAtRunTime(Context c, String titleId) throws IOException {
        // PackEngine has no repo() method; PackNative.repo() also starts CPython and belongs in :pack only.
        try {
            return RuntimeShaderMap.compilesAtRunTime(Kits.tables(c, titleId), titleId);
        } catch (IOException e) {
            // L.A. Noire's explicitly non-release scaffold has no checked-in map yet. Its game.tsv
            // marks runtime GLSLC as expected, so it gets one bounded first-boot capture sweep.
            if (provisionalRuntimeExpected(c, titleId)) return true;
            throw e;
        }
    }

    static int missingInPack(Context c, String titleId, File pack, File work) throws IOException {
        File library = new File(pack, "shaders/v-" + dev.nxnative.android.BuildConfig.NX_DMSH_VK_CHAIN + "/dmsh_vk.lib");
        if (provisionalRuntimeExpected(c, titleId)) {
            File job = new File(new File(work, "ondevice"), "job.json");
            File splitMap = new File(job.getParentFile(), "split/shader_map.tsv");
            java.util.Set<String> captureKeys = splitMap.isFile()
                    ? RuntimeShaderMap.capturedKeys(splitMap) : java.util.Collections.emptySet();
            if (captured(captureDir(work)) > 0 && captureKeys.isEmpty()) {
                throw new IOException("The boot capture produced GLSLC files, but the full-scan shader table did not record any /glslc_capture/ entries: " + splitMap);
            }
            // Keep every file-backed profile key mandatory, then add the actual capture keys
            // from this split. A present static shader_map.tsv must not hide the capture set.
            return RuntimeShaderMap.missingProfileAndCaptured(Kits.tables(c, titleId), splitMap, titleId, library);
        }
        return RuntimeShaderMap.missing(Kits.tables(c, titleId), titleId, library);
    }

    /** The buttons the title's capture boot presses (RuntimeShaderMap.captureKeys), "" for none or an APK without the profile */
    static String captureKeys(Context c, String titleId) {
        try { return RuntimeShaderMap.captureKeys(Kits.tables(c, titleId), titleId); }
        catch (IOException e) { Log.w(TAG, "capture: no capture keys for " + titleId + " (" + e.getMessage() + ")"); return ""; }
    }

    static File captureDir(File work) { return new File(work, "glslc_capture"); }

    static int captured(File dir) {
        String[] l = dir.list((d, n) -> n.endsWith(".glslc"));
        return l == null ? 0 : l.length;
    }

    /**
     * Captures the game's run-time shaders when the capture folder holds fewer than {@code need}; returns true when the folder has enough afterwards.
     * {@code game} and {@code pack} are the prepared input and pack; {@code cancelled} ends the wait early.
     */
    boolean capture(String titleId, File work, File game, File pack, int need, Prepare.Progress p, java.util.function.BooleanSupplier cancelled) throws IOException {
        File dir = captureDir(work);
        boolean openEnded = need <= 0;   // the one provisional profile has unknown runtime shader count; sweep until game exit or CAPTURE_MS
        if (!openEnded && captured(dir) >= need) return true;
        if (!dir.isDirectory() && !dir.mkdirs()) throw new IOException("Finishing graphics setup could not make its folder. " + Prepare.RETRY_SHARE + "\n" + dir);
        // A game already running (the player's, perhaps another title) would count as this capture's start, and endGame() would then end it, unsaved
        if (gameAlive()) throw new IOException("Finishing graphics setup needs the game to start, and a game is running. Close it, then tap Retry.");
        File save = new File(work, "shader-capture-save");
        CaptureAttempt attempt = CaptureAttempt.create(dir);
        try {
            p.on(0, "Finishing graphics setup");
            Intent i = ShaderCapture.intent(c, titleId, game, pack, dir, save, captureKeys(c, titleId), attempt.id());
            try {
                c.startActivity(i);
            } catch (RuntimeException e) {
                throw new IOException("Android did not let graphics setup start. Open the app and tap Retry.", e);
            }
            long t0 = SystemClock.elapsedRealtime();
            boolean seen = false;
            while (!cancelled.getAsBoolean()) {
                SystemClock.sleep(1000);
                String activityFailure = attempt.failure();
                if (activityFailure != null) throw new IOException("Finishing graphics setup failed: " + activityFailure + ". " + Prepare.RETRY_SHARE);
                int have = captured(dir);
                Boolean alive = attemptAlive(attempt);
                seen |= attempt.wasStarted();
                if (!openEnded && have >= need) { p.on(100, "Finishing graphics setup"); break; }
                long t = SystemClock.elapsedRealtime() - t0;
                // An unreadable /proc entry is not proof that the Activity exited. Keep waiting;
                // cleanup independently fails closed if it cannot re-verify the process identity.
                if (seen && Boolean.FALSE.equals(alive)) { Log.w(TAG, "capture: the game ended with " + have + (openEnded ? " runtime shaders" : " of " + need)); break; }
                if (!seen && !attempt.wasStarted() && t > START_MS) throw new IOException("Finishing graphics setup could not start the game. " + Prepare.RETRY_SHARE);
                if (attempt.wasStarted()) seen = true;
                if (t > CAPTURE_MS) { Log.w(TAG, "capture: " + have + (openEnded ? " runtime shaders" : " of " + need) + " after " + t / 1000 + " s"); break; }
                int pct = openEnded ? (int) Math.min(95, 5 + t * 90 / CAPTURE_MS)
                        : (int) Math.min(95, 5 + have * 90L / Math.max(1, need));
                String detail = openEnded
                        ? String.format(java.util.Locale.ROOT, "Finishing graphics setup: captured %,d runtime shaders", have)
                        : String.format(java.util.Locale.ROOT, "Finishing graphics setup: %,d of %,d", have, need);
                p.on(pct, detail);
            }
        } finally {
            endGame(attempt);   // only the Activity acknowledged by this attempt may be stopped
        }
        if (cancelled.getAsBoolean()) throw new IOException("Build cancelled.");
        return openEnded ? captured(dir) > 0 : captured(dir) >= need;
    }

    /**
     * Resets a failed first pass after a successful provisional capture, allowing the full
     * RomFS split to run again with DM_GLSLC_CAPTURE set. The ordinary shader stage still
     * enforces its real profile map/facts/pairs guard.
     */
    static void rerunForCapture(File work, File jobFile) throws IOException {
        File od = jobFile.getParentFile();
        File env = new File(od, "env.txt");
        String text = env.isFile() ? new String(Files.readAllBytes(env.toPath()), StandardCharsets.UTF_8) : "";
        Files.write(env.toPath(), withLine(text, ENV + "=" + captureDir(work).getPath()).getBytes(StandardCharsets.UTF_8));
        try {
            JSONObject o = new JSONObject(new String(Files.readAllBytes(jobFile.toPath()), StandardCharsets.UTF_8));
            JSONObject steps = o.optJSONObject("steps");
            if (steps == null) throw new IOException("The provisional capture cannot resume: job.json has no steps: " + jobFile);
            for (String s : new String[] {"split", "shaders", "pack"}) {
                JSONObject st = steps.optJSONObject(s);
                if (st == null) { st = new JSONObject(); steps.put(s, st); }
                st.put("state", "pending").put("done", 0).put("total", 0).put("stage", "");
            }
            o.put("state", "pending").put("step", "split").put("reason", "").put("error", "");
            o.remove("shaders_missing");
            o.remove("shaders_failed");
            o.remove("shader_cache");
            Files.write(jobFile.toPath(), o.toString(1).getBytes(StandardCharsets.UTF_8));
        } catch (JSONException e) {
            throw new IOException("The provisional capture cannot resume: job.json cannot be reset: " + e.getMessage());
        }
    }

    /** Points the packer's tools at the capture folder and sets the job back to its split step, so Prepare resumes it from there */
    static void rerun(File work, File jobFile) throws IOException {
        File od = jobFile.getParentFile();
        File env = new File(od, "env.txt");
        String text = env.isFile() ? new String(Files.readAllBytes(env.toPath()), StandardCharsets.UTF_8) : "";
        Files.write(env.toPath(), withLine(text, ENV + "=" + captureDir(work).getPath()).getBytes(StandardCharsets.UTF_8));
        try {
            JSONObject o = new JSONObject(new String(Files.readAllBytes(jobFile.toPath()), StandardCharsets.UTF_8));
            JSONObject steps = o.optJSONObject("steps");
            if (steps == null) throw new IOException("Finishing graphics setup could not go on with the build. " + Prepare.RETRY_SHARE + "\njob.json has no steps: " + jobFile);
            for (String s : new String[] {"split", "shaders", "pack"}) {
                JSONObject st = steps.optJSONObject(s);
                if (st == null) { st = new JSONObject(); steps.put(s, st); }
                st.put("state", "pending").put("done", 0).put("total", 0).put("stage", "");
            }
            o.put("state", "pending").put("step", "split").put("reason", "").put("error", "");
            o.remove("shaders_missing");
            o.remove("shaders_failed");
            o.remove("shader_cache");
            Files.write(jobFile.toPath(), o.toString(1).getBytes(StandardCharsets.UTF_8));
        } catch (JSONException e) {
            throw new IOException("Finishing graphics setup could not go on with the build. " + Prepare.RETRY_SHARE + "\njob.json cannot be reset: " + e.getMessage());
        }
    }

    /** Refuses to launch a capture over an existing game process. A missing process list is not proof of absence. */
    private boolean gameAlive() throws IOException {
        ActivityManager am = c.getSystemService(ActivityManager.class);
        if (am == null) throw new IOException("Android could not verify whether a game is already running. Close the game and tap Retry.");
        List<ActivityManager.RunningAppProcessInfo> processes = am.getRunningAppProcesses();
        if (processes == null) throw new IOException("Android did not provide the running-process list; graphics capture was not started.");
        String expected = c.getPackageName() + ":game";
        for (ActivityManager.RunningAppProcessInfo process : processes) {
            if (expected.equals(process.processName)) return true;
        }
        return false;
    }

    /** null means identity could not be inspected; callers must not treat that as process death. */
    private Boolean attemptAlive(CaptureAttempt attempt) {
        int pid;
        long startTicks;
        try { pid = attempt.pid(); startTicks = attempt.processStartTicks(); }
        catch (IOException e) { Log.w(TAG, "capture: cannot inspect acknowledged process: " + e); return null; }
        if (pid <= 0 || startTicks <= 0) return null;
        try { return CaptureAttempt.readProcessStartTicks(pid) == startTicks; }
        catch (IOException e) { Log.w(TAG, "capture: cannot verify acknowledged process: " + e); return null; }
    }
    /**
     * Ends only the :game PID acknowledged by this capture attempt. Never edits the
     * gameplay last-exit.txt record and never kills an unrelated :game process.
     */
    private void endGame(CaptureAttempt attempt) {
        int pid;
        long startTicks;
        try { pid = attempt.pid(); startTicks = attempt.processStartTicks(); }
        catch (IOException e) { Log.w(TAG, "capture: cannot read owned Activity identity: " + e); return; }
        if (pid <= 0 || startTicks <= 0) return;
        ActivityManager am = c.getSystemService(ActivityManager.class);
        List<ActivityManager.RunningAppProcessInfo> processes = am == null ? null : am.getRunningAppProcesses();
        if (processes == null) return;
        String expected = c.getPackageName() + ":game";
        for (ActivityManager.RunningAppProcessInfo process : processes) {
            if (process.pid == pid && expected.equals(process.processName)) {
                try {
                    if (CaptureAttempt.readProcessStartTicks(pid) != startTicks) {
                        Log.w(TAG, "capture: refusing cleanup because the PID was reused");
                        return;
                    }
                } catch (IOException e) { Log.w(TAG, "capture: cannot verify process identity; refusing cleanup: " + e); return; }
                android.os.Process.killProcess(pid);
                SystemClock.sleep(1500);
                return;
            }
        }
    }

    static String withLine(String text, String line) {
        String key = line.substring(0, line.indexOf('=') + 1);
        List<String> out = new ArrayList<>();
        for (String l : (text == null ? "" : text).split("\n")) if (!l.trim().isEmpty() && !l.trim().startsWith(key)) out.add(l);
        out.add(line);
        return String.join("\n", out) + "\n";   // every line ended: an append to the file (another tool's line) never runs into the last one (Engage's env.txt read "DMSH_VK_XLATE_J=4DMSH_VK_XLATE_J=4")
    }

}
