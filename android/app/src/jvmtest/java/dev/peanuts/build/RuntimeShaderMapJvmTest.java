package dev.peanuts.build;

import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.util.zip.ZipEntry;
import java.util.zip.ZipOutputStream;

/** Regression tests for a profile that ships static shaders and also compiles additional GLSLC at run time. */
public final class RuntimeShaderMapJvmTest {
    private static final String LA_NOIRE = "0100830004FB6000";
    private static final String OTHER = "0100000000000000";

    private static void check(boolean ok, String message) {
        if (!ok) throw new AssertionError(message);
    }

    private static byte[] tools(String title, String game, String map) throws IOException {
        ByteArrayOutputStream bytes = new ByteArrayOutputStream();
        try (ZipOutputStream zip = new ZipOutputStream(bytes)) {
            zip.putNextEntry(new ZipEntry("dm/games/" + title + "/game.tsv"));
            zip.write(game.getBytes(StandardCharsets.UTF_8));
            zip.closeEntry();
            if (map != null) {
                zip.putNextEntry(new ZipEntry("dm/games/" + title + "/shader_map.tsv"));
                zip.write(map.getBytes(StandardCharsets.UTF_8));
                zip.closeEntry();
            }
        }
        return bytes.toByteArray();
    }

    private static boolean provisional(byte[] tools, String title) throws IOException {
        return RuntimeShaderMap.provisionalRuntimeExpected(new ByteArrayInputStream(tools), title);
    }

    private static boolean compiles(byte[] tools, String title) throws IOException {
        return RuntimeShaderMap.compilesAtRunTime(new ByteArrayInputStream(tools), title);
    }

    public static void main(String[] args) throws Exception {
        String marked = "# NOT RELEASE-READY\\nshader_note\\tRuntime GLSLC expected; experimental capture\\n";
        String unmarked = "# NOT RELEASE-READY\\nname\\tL.A. Noire\\n";
        String staticMap = "vs.bin\\t0\\tvertex\\t0123456789abcdef\\t/final/main.nso#VS@0x100\\n";
        String runtimeMap = "vs.bin\\t0\\tvertex\\t0123456789abcdef\\t/glslc_capture/0123456789abcdef.glsl\\n";

        byte[] mixed = tools(LA_NOIRE, marked, staticMap);
        check(provisional(mixed, LA_NOIRE), "explicit L.A. Noire runtime marker must survive a present static shader map");
        check(compiles(mixed, LA_NOIRE), "a mixed static/runtime profile must enter runtime capture");

        byte[] noMarker = tools(LA_NOIRE, unmarked, staticMap);
        check(!provisional(noMarker, LA_NOIRE), "a static map alone must not enable provisional capture");
        check(!compiles(noMarker, LA_NOIRE), "a static-only map without the explicit marker is not runtime");

        byte[] noMap = tools(LA_NOIRE, marked, null);
        check(provisional(noMap, LA_NOIRE), "the existing no-map provisional profile remains supported");
        check(compiles(noMap, LA_NOIRE), "the existing no-map provisional profile remains runtime-expected");

        byte[] otherTitle = tools(OTHER, marked, staticMap);
        check(!provisional(otherTitle, OTHER), "the L.A. Noire exception must not leak to other titles");

        byte[] declaredRuntime = tools(OTHER, unmarked, runtimeMap);
        check(compiles(declaredRuntime, OTHER), "an explicit /glslc_capture/ map entry remains sufficient");
        System.out.println("ok");
    }
}
