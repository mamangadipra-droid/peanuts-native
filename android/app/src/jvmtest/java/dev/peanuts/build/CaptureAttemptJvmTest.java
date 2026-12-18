package dev.peanuts.build;

import java.io.File;
import java.nio.file.Files;
import java.util.concurrent.atomic.AtomicReference;

public final class CaptureAttemptJvmTest {
    public static void main(String[] args) throws Exception {
        File root = Files.createTempDirectory("capture-attempt-test").toFile();
        try {
            CaptureAttempt a = CaptureAttempt.create(root);
            if (a.id() == null || a.id().isEmpty()) throw new AssertionError("missing ID");
            if (a.wasStarted() || a.pid() != -1) throw new AssertionError("new attempt already started");
            long ticks = CaptureAttempt.readProcessStartTicks((int) ProcessHandle.current().pid());
            a.activityStarted(4321, ticks);
            if (!a.wasStarted() || a.pid() != 4321 || a.processStartTicks() != ticks) throw new AssertionError("start acknowledgement not read");
            Thread[] writers = new Thread[8];
            AtomicReference<Throwable> writeFailure = new AtomicReference<>();
            for (int i = 0; i < writers.length; i++) {
                writers[i] = new Thread(() -> {
                    try { a.activityStarted(4321, ticks); }
                    catch (Throwable e) { writeFailure.compareAndSet(null, e); }
                });
                writers[i].start();
            }
            for (Thread writer : writers) writer.join();
            if (writeFailure.get() != null) throw new AssertionError("concurrent event publication failed", writeFailure.get());
            if (!a.wasStarted() || a.pid() != 4321 || a.processStartTicks() != ticks)
                throw new AssertionError("concurrent acknowledgement publication corrupted the event");
            File[] leftovers = a.directory().listFiles((dir, name) -> name.endsWith(".tmp"));
            if (leftovers == null || leftovers.length != 0) throw new AssertionError("temporary event files leaked");
            if (a.failure() != null) throw new AssertionError("unexpected failure");
            a.activityFailed("native startup failed\nwith detail");
            if (!"native startup failed with detail".equals(a.failure())) throw new AssertionError("failure not normalized");
            CaptureAttempt reopened = CaptureAttempt.open(a.directory(), a.id());
            if (reopened.pid() != 4321 || !a.id().equals(reopened.id())) throw new AssertionError("reopen lost attempt identity");
            boolean rejected = false;
            try { CaptureAttempt.open(a.directory(), "stale-attempt"); }
            catch (java.io.IOException expected) { rejected = true; }
            if (!rejected) throw new AssertionError("stale identity accepted");
            System.out.println("CaptureAttemptJvmTest: PASS");
        } finally {
            delete(root);
        }
    }

    private static void delete(File file) {
        File[] children = file.listFiles();
        if (children != null) for (File child : children) delete(child);
        file.delete();
    }
}
