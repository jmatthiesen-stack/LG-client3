package de.legendeninsel.plugin.feed;

/** Fehler mit HTTP-Status und einer Meldung fuer die Web-App. */
public final class FeedException extends RuntimeException {
    public final int status;

    public FeedException(int status, String message) {
        super(message);
        this.status = status;
    }
}
