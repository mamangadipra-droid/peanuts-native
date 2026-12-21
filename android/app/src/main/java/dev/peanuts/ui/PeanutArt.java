package dev.peanuts.ui;

import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Path;

/** NATIVE Geometric N / Play emblem used by the Home background, setup, About and shader preparation. */
final class PeanutArt {
    static final float[] ZIG = {54, 18, 48, 30, 58, 42, 50, 54, 59, 68, 54, 92};
    private final Paint fill = new Paint(Paint.ANTI_ALIAS_FLAG), line = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Path left = new Path(), right = new Path(), crack = new Path();
    private int ink = 255;
    PeanutArt() {
        left.moveTo(0, 0); left.lineTo(ZIG[0], ZIG[1]);
        for (int i = 2; i < ZIG.length; i += 2) left.lineTo(ZIG[i], ZIG[i + 1]);
        left.lineTo(0, 108); left.close();
        right.moveTo(108, 0); right.lineTo(ZIG[0], ZIG[1]);
        for (int i = 2; i < ZIG.length; i += 2) right.lineTo(ZIG[i], ZIG[i + 1]);
        right.lineTo(108, 108); right.close();
        line.setStyle(Paint.Style.STROKE); line.setStrokeJoin(Paint.Join.ROUND); line.setStrokeCap(Paint.Cap.ROUND);
    }
    void draw(Canvas c, float crackT, float swing, float deg, int alpha) { draw(c, crackT, swing, deg, alpha, 0, 0, 0); }
    void draw(Canvas c, float crackT, float swing, float deg, int alpha, float shellDrop, float dropTop, float dropBottom) {
        int layer = alpha < 255 ? c.saveLayerAlpha(0, 0, 108, 108, Math.max(0, alpha)) : -1;
        if (swing > 0) { node(c, swing, dropTop, 45, 35, 4.2f); node(c, swing, dropBottom, 62, 69, 3.4f); }
        if (swing <= 0 && deg == 0) drawMark(c); else { half(c, left, -deg, -1, shellDrop); half(c, right, deg, 1, shellDrop); }
        if (crackT > 0 && swing < 1) {
            crack.rewind(); float end = 18 + (92 - 18) * crackT; crack.moveTo(ZIG[0], ZIG[1]);
            for (int i = 2; i < ZIG.length; i += 2) {
                if (ZIG[i + 1] <= end) { crack.lineTo(ZIG[i], ZIG[i + 1]); continue; }
                float f = (end - ZIG[i - 1]) / (ZIG[i + 1] - ZIG[i - 1]);
                crack.lineTo(ZIG[i - 2] + (ZIG[i] - ZIG[i - 2]) * f, end); break;
            }
            line.setColor(0xFF00BFE8); line.setStrokeWidth(1.8f); line.setAlpha((int)(255 * (1 - swing)));
            c.save(); c.drawPath(crack, line); c.restore(); line.setAlpha(255);
        }
        if (layer >= 0) c.restoreToCount(layer);
    }
    private void node(Canvas c, float swing, float drop, float x, float y, float radius) {
        if (drop >= 1) return;
        int a = (int)(255 * Math.min(1f, swing * 2) * (drop > .5f ? 1 - (drop - .5f) * 2 : 1));
        c.save(); c.translate(0, 30 * drop * drop); c.rotate(18 * drop, x, y);
        fill.setColor(0xFF00BFE8); fill.setAlpha(a); c.drawCircle(x, y, radius, fill);
        fill.setColor(0xFFA9D8E9); fill.setAlpha(a); c.drawCircle(x - radius * .25f, y - radius * .25f, radius * .38f, fill);
        c.restore(); fill.setAlpha(255);
    }
    private void half(Canvas c, Path side, float deg, int out, float drop) {
        if (drop >= 1) return;
        ink = drop > .3f ? (int)(255 * (1 - (drop - .3f) / .7f)) : 255;
        c.save(); if (drop > 0) c.translate(out * 8 * drop, 30 * drop * drop);
        c.rotate(deg + out * 18 * drop, 54, 90); c.clipPath(side); drawMark(c); c.restore(); ink = 255;
    }
    private void drawMark(Canvas c) {
        c.save(); c.scale(108f / 512f, 108f / 512f); fill.setAlpha(ink);
        Path circuit = new Path();
        circuit.moveTo(0,142); circuit.lineTo(65,142); circuit.lineTo(93,170); circuit.lineTo(93,218); circuit.lineTo(60,218); circuit.lineTo(60,260);
        circuit.moveTo(512,112); circuit.lineTo(454,112); circuit.lineTo(424,142); circuit.lineTo(424,186);
        circuit.moveTo(90,0); circuit.lineTo(90,54); circuit.lineTo(128,54); circuit.lineTo(150,76);
        circuit.moveTo(400,512); circuit.lineTo(400,447); circuit.lineTo(366,447); circuit.lineTo(344,425);
        line.setColor(0xFFA9D8E9); line.setStrokeWidth(9); line.setAlpha((int)(ink * .8f)); c.drawPath(circuit, line);
        Path n = new Path(); n.moveTo(91,374); n.lineTo(126,112); n.lineTo(182,112); n.lineTo(327,320); n.lineTo(377,112); n.lineTo(431,112); n.lineTo(373,408); n.lineTo(325,408); n.lineTo(177,207); n.lineTo(145,374); n.close();
        fill.setColor(0xFF06234A); fill.setAlpha(ink); c.drawPath(n, fill);
        Path cyan = new Path(); cyan.moveTo(111,91); cyan.lineTo(164,91); cyan.lineTo(367,315); cyan.lineTo(405,91); cyan.lineTo(459,91); cyan.lineTo(407,423); cyan.lineTo(356,423); cyan.lineTo(155,201); cyan.close();
        fill.setColor(0xFF00BFE8); fill.setAlpha(ink); c.drawPath(cyan, fill);
        Path blue = new Path(); blue.moveTo(164,91); blue.lineTo(216,149); blue.lineTo(369,319); blue.lineTo(353,423); blue.lineTo(302,365); blue.lineTo(155,201); blue.close();
        fill.setColor(0xFF0879D8); fill.setAlpha(ink); c.drawPath(blue, fill);
        Path play = new Path(); play.moveTo(211,286); play.lineTo(211,355); play.cubicTo(211,371,217,371,227,362); play.lineTo(281,332); play.cubicTo(296,323,296,323,281,314); play.lineTo(227,280); play.cubicTo(211,271,211,271,211,286); play.close();
        fill.setColor(0xFF06234A); fill.setAlpha(ink); c.drawPath(play, fill);
        fill.setAlpha(255); line.setAlpha(255); c.restore();
    }
}