package de.partyjukebox.jukebox;

import android.app.Activity;
import android.view.ContextThemeWrapper;

import androidx.mediarouter.app.MediaRouteChooserDialog;
import androidx.mediarouter.app.MediaRouteControllerDialog;
import androidx.mediarouter.media.MediaRouteSelector;

import com.google.android.gms.cast.framework.CastContext;
import com.google.android.gms.cast.framework.CastSession;
import com.google.android.gms.cast.framework.SessionManagerListener;
import com.google.android.gms.common.ConnectionResult;
import com.google.android.gms.common.GoogleApiAvailability;

import org.json.JSONException;
import org.json.JSONObject;

/**
 * Sendet Jukester direkt aus der App an Chromecast, Google TV und Fernseher mit Google Cast.
 * Der Fernseher bekommt nur Raum, Schlüssel und die eigene Internetadresse und lädt das Spiel dann selbst.
 * Alles hier läuft auf dem Haupt-Thread.
 */
final class Sender {
    interface Stand {
        void verbunden(boolean an, String name);
    }

    private static final String KANAL = "urn:x-cast:jukester";
    private final Activity activity;
    private final Stand stand;
    private CastContext cast;
    private String raum = "";
    private String schluessel = "";
    private String basis = "";
    private String geschickt = "";

    private final SessionManagerListener<CastSession> hoerer = new SessionManagerListener<CastSession>() {
        @Override public void onSessionStarted(CastSession s, String id) { neu(); }
        @Override public void onSessionResumed(CastSession s, boolean wasSuspended) { neu(); }
        @Override public void onSessionEnded(CastSession s, int error) { geschickt = ""; stand.verbunden(false, ""); }
        @Override public void onSessionStarting(CastSession s) { }
        @Override public void onSessionStartFailed(CastSession s, int error) { stand.verbunden(false, ""); }
        @Override public void onSessionEnding(CastSession s) { }
        @Override public void onSessionResuming(CastSession s, String id) { }
        @Override public void onSessionResumeFailed(CastSession s, int error) { stand.verbunden(false, ""); }
        @Override public void onSessionSuspended(CastSession s, int reason) { }
    };

    Sender(Activity activity, Stand stand) {
        this.activity = activity;
        this.stand = stand;
        // Ohne Google-Dienste (zum Beispiel Fire-Tablets) bleibt es beim Weg über den Browser
        try {
            if (GoogleApiAvailability.getInstance().isGooglePlayServicesAvailable(activity) != ConnectionResult.SUCCESS) return;
            cast = CastContext.getSharedInstance(activity.getApplicationContext());
            cast.getSessionManager().addSessionManagerListener(hoerer, CastSession.class);
        } catch (RuntimeException e) {
            cast = null;
        }
    }

    boolean da() {
        return cast != null;
    }

    /** Kommt von der Spielseite, bei jedem neuen Raum und nach jedem Laden */
    void raum(String kennung, String raum, String schluessel, String basis) {
        if (cast == null || kennung == null || !kennung.matches("[0-9A-F]{8}") || raum == null || !raum.matches("[A-Z]{4}")
                || schluessel == null || !schluessel.matches("[\\w-]{8,60}") || basis == null || !basis.matches("https://[\\w.-]+(:\\d+)?(/[\\w./-]*)?")) return;
        cast.setReceiverApplicationId(kennung);
        this.raum = raum;
        this.schluessel = schluessel;
        this.basis = basis;
        CastSession s = sitzung();
        if (s != null) schicken(s);
    }

    /** Öffnet sofort die Geräteliste. Läuft schon etwas, zeigt Google hier „Streaming beenden“. */
    void waehlen() {
        if (cast == null) return;
        MediaRouteSelector auswahl = cast.getMergedSelector();
        if (auswahl == null) return;
        ContextThemeWrapper optik = new ContextThemeWrapper(activity, androidx.appcompat.R.style.Theme_AppCompat);
        if (sitzung() != null) {
            new MediaRouteControllerDialog(optik).show();
        } else {
            MediaRouteChooserDialog d = new MediaRouteChooserDialog(optik);
            d.setRouteSelector(auswahl);
            d.show();
        }
    }

    void ende() {
        if (cast != null) cast.getSessionManager().removeSessionManagerListener(hoerer, CastSession.class);
    }

    private CastSession sitzung() {
        CastSession s = cast == null ? null : cast.getSessionManager().getCurrentCastSession();
        return s != null && s.isConnected() ? s : null;
    }

    private void neu() {
        geschickt = "";
        CastSession s = sitzung();
        if (s != null) schicken(s);
    }

    private void schicken(CastSession s) {
        String name = s.getCastDevice() == null ? "" : s.getCastDevice().getFriendlyName();
        if (raum.isEmpty()) return;
        try {
            String text = new JSONObject().put("raum", raum).put("k", schluessel).put("basis", basis).toString();
            if (!text.equals(geschickt)) {
                geschickt = text;
                s.sendMessage(KANAL, text);
            }
            stand.verbunden(true, name);
        } catch (JSONException e) {
            stand.verbunden(false, "");
        }
    }
}
