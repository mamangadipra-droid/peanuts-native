package dev.peanuts.build;

import java.io.File;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.AtomicMoveNotSupportedException;
import java.nio.file.Files;
import java.nio.file.StandardCopyOption;
import java.util.UUID;

/**
 * Filesystem rendezvous for one internal shader-capture launch.
 *
 * The BuildService process owns the attempt's terminal result. GameActivity,
 * which runs in :game, may publish only observations (started or failed).
 * Each attempt has its own directory, so stale Activities cannot overwrite a
 * later attempt's observations.
 */
public final class CaptureAttempt {
    private static final String ID = "attempt-id";
    private static final String STARTED = "activity-started";
    private static final String FAILURE = "activity-error";

    private final File directory;
    private final String id;

    private CaptureAttempt(File directory, String id) {
        this.directory = directory;
        this.id = id;
    }

    /** Creates a fresh, unguessable attempt directory and its identity marker. */
    public static CaptureAttempt create(File parent) throws IOException {
        if (!parent.isDirectory() && !parent.mkdirs()) {
            throw new IOException("Cannot create capture attempt directory: " + parent);
        }
        String id = UUID.randomUUID().toString();
        File dir = new File(parent, "attempt-" + id);
        if (!dir.mkdir()) throw new IOException("Cannot create unique capture attempt: " + dir);
        writeNew(new File(dir, ID), id + "\n");
        return new CaptureAttempt(dir, id);
    }

    /** Reopens an attempt only when the directory's identity marker matches. */
    public static CaptureAttempt open(File directory, String expectedId) throws IOException {
        if (directory == null || expectedId == null || expectedId.isEmpty()) {
            throw new IOException("Missing capture attempt identity");
        }
        File marker = new File(directory, ID);
        if (!marker.isFile()) throw new IOException("Capture attempt marker is missing");
        String actual = new String(Files.readAllBytes(marker.toPath()), StandardCharsets.UTF_8).trim();
        if (!expectedId.equals(actual)) throw new IOException("Stale or mismatched capture attempt");
        return new CaptureAttempt(directory, actual);
    }

    public String id() { return id; }
    public File directory() { return directory; }

    /** Activity-side acknowledgement; safe to repeat for the same attempt. */
    public void activityStarted(int pid, long processStartTicks) throws IOException {
        if (pid <= 0 || processStartTicks <= 0) throw new IOException("Invalid capture Activity process identity");
        publish(new File(directory, STARTED), "id=" + id + "\npid=" + pid + "\nstart_ticks=" + processStartTicks + "\n");
    }

    /** Activity-side failure observation; the worker remains terminal-state owner. */
    public void activityFailed(String message) throws IOException {
        String safe = String.valueOf(message).replace('\n', ' ').replace('\r', ' ');
        publish(new File(directory, FAILURE), "id=" + id + "\nmessage=" + safe + "\n");
    }

    public boolean wasStarted() {
        try { return pid() > 0 && processStartTicks() > 0; }
        catch (IOException e) { return false; }
    }

    /** PID acknowledged by this attempt, or -1 when its Activity has not started. */
    public int pid() throws IOException {
        File file = new File(directory, STARTED);
        if (!file.isFile()) return -1;
        String text = new String(Files.readAllBytes(file.toPath()), StandardCharsets.UTF_8);
        if (!text.startsWith("id=" + id + "\n")) return -1;
        for (String line : text.split("\n")) {
            if (line.startsWith("pid=")) {
                try { int value = Integer.parseInt(line.substring(4)); return value > 0 ? value : -1; }
                catch (NumberFormatException e) { return -1; }
            }
        }
        return -1;
    }

    /** Linux /proc starttime (field 22), used with PID to reject PID reuse. */
    public long processStartTicks() throws IOException {
        File file = new File(directory, STARTED);
        if (!file.isFile()) return -1;
        String text = new String(Files.readAllBytes(file.toPath()), StandardCharsets.UTF_8);
        if (!text.startsWith("id=" + id + "\n")) return -1;
        for (String line : text.split("\n")) {
            if (line.startsWith("start_ticks=")) {
                try { long value = Long.parseLong(line.substring("start_ticks=".length())); return value > 0 ? value : -1; }
                catch (NumberFormatException e) { return -1; }
            }
        }
        return -1;
    }

    public static long readProcessStartTicks(int pid) throws IOException {
        if (pid <= 0) throw new IOException("Invalid process PID");
        String stat = new String(Files.readAllBytes(new File("/proc/" + pid + "/stat").toPath()), StandardCharsets.UTF_8);
        int close = stat.lastIndexOf(')');
        if (close < 0 || close + 2 >= stat.length()) throw new IOException("Malformed /proc process stat");
        String[] fields = stat.substring(close + 2).trim().split("\\s+");
        if (fields.length <= 19) throw new IOException("Incomplete /proc process stat");
        try {
            long value = Long.parseLong(fields[19]);
            if (value <= 0) throw new IOException("Invalid process start time");
            return value;
        } catch (NumberFormatException e) {
            throw new IOException("Invalid process start time", e);
        }
    }
    public String failure() throws IOException {
        File file = new File(directory, FAILURE);
        if (!file.isFile()) return null;
        String text = new String(Files.readAllBytes(file.toPath()), StandardCharsets.UTF_8);
        if (!text.startsWith("id=" + id + "\n")) return null;
        for (String line : text.split("\n")) {
            if (line.startsWith("message=")) return line.substring("message=".length());
        }
        return "Capture Activity failed without a diagnostic message";
    }

    private static void writeNew(File file, String text) throws IOException {
        Files.write(file.toPath(), text.getBytes(StandardCharsets.UTF_8));
    }

    private static void publish(File file, String text) throws IOException {
        // Unique temporary files prevent concurrent/recreated Activities from
        // truncating one another's in-progress event before the final rename.
        File tmp = Files.createTempFile(file.getParentFile().toPath(),
                file.getName() + ".", ".tmp").toFile();
        try {
            Files.write(tmp.toPath(), text.getBytes(StandardCharsets.UTF_8));
            try {
                Files.move(tmp.toPath(), file.toPath(), StandardCopyOption.ATOMIC_MOVE,
                        StandardCopyOption.REPLACE_EXISTING);
            } catch (AtomicMoveNotSupportedException e) {
                Files.move(tmp.toPath(), file.toPath(), StandardCopyOption.REPLACE_EXISTING);
            }
        } finally {
            Files.deleteIfExists(tmp.toPath());
        }
    }
}
