package de.legendeninsel.util;

import java.util.ArrayDeque;
import java.util.Deque;

/** Zaehlt Linksklicks und Rechtsklicks der letzten Sekunde (wird vom Mixin gefuettert). */
public final class ClickTracker {
    private static final Deque<Long> LEFT = new ArrayDeque<>();
    private static final Deque<Long> RIGHT = new ArrayDeque<>();

    private ClickTracker() {}

    public static void left() { LEFT.addLast(System.currentTimeMillis()); }

    public static void right() { RIGHT.addLast(System.currentTimeMillis()); }

    public static int leftCps() { return prune(LEFT); }

    public static int rightCps() { return prune(RIGHT); }

    private static int prune(Deque<Long> d) {
        long now = System.currentTimeMillis();
        while (!d.isEmpty() && now - d.peekFirst() > 1000) {
            d.pollFirst();
        }
        return d.size();
    }
}
