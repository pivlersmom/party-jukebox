package de.partyjukebox.player;

import android.app.Activity;
import android.app.AlertDialog;
import android.view.ContextThemeWrapper;
import android.widget.ArrayAdapter;
import android.widget.Toast;

import androidx.mediarouter.app.MediaRouteControllerDialog;
import androidx.mediarouter.media.MediaRouteSelector;
import androidx.mediarouter.media.MediaRouter;

import com.google.android.gms.cast.framework.CastContext;
import com.google.android.gms.cast.framework.CastSession;
import com.google.android.gms.cast.framework.SessionManagerListener;

import org.json.JSONException;
import org.json.JSONObject;

import java.util.ArrayList;
import java.util.List;

/**
 * Bringt die TV-Anzeige von JUKEIT über Google Cast auf den Fernseher.
 * Der Fernseher bekommt nur ihre Adresse im Heimnetz und lädt sie dann selbst. Ton läuft darüber keiner.
 * Alles hier läuft auf dem Haupt-Thread.
 */
final class TvCast {
    private static final String KANAL = "urn:x-cast:jukester";   // derselbe Empfänger wie beim Musikquiz Jukester
    private final Activity activity;
    private final CastContext cast;
    private String url = "";
    private AlertDialog offen;

    private final SessionManagerListener<CastSession> hoerer = new SessionManagerListener<CastSession>() {
        @Override public void onSessionStarted(CastSession s, String id) { schicken(s); }
        @Override public void onSessionResumed(CastSession s, boolean wasSuspended) { stand(true, s); }
        @Override public void onSessionEnded(CastSession s, int error) { AppLog.INSTANCE.add("Google Cast: beendet (" + error + ")"); stand(false, s); }
        @Override public void onSessionStarting(CastSession s) { }
        @Override public void onSessionStartFailed(CastSession s, int error) {
            AppLog.INSTANCE.add("Google Cast: Start fehlgeschlagen (" + error + ")");
            Toast.makeText(activity, "Der Fernseher hat nicht geantwortet.", Toast.LENGTH_LONG).show();
        }
        @Override public void onSessionEnding(CastSession s) { }
        @Override public void onSessionResuming(CastSession s, String id) { }
        @Override public void onSessionResumeFailed(CastSession s, int error) { stand(false, s); }
        @Override public void onSessionSuspended(CastSession s, int reason) { }
    };

    TvCast(Activity activity) {
        this.activity = activity;
        cast = CastContext.getSharedInstance(activity.getApplicationContext());
        cast.getSessionManager().addSessionManagerListener(hoerer, CastSession.class);
    }

    /** Geräteliste öffnen. Läuft schon etwas, zeigt Google hier „Streaming beenden“. */
    void waehlen(String kennung, String adresse) {
        if (kennung == null || !kennung.matches("[0-9A-F]{8}") || adresse == null || !adresse.matches("http://[\\d.]+(:\\d+)?/tv\\.html")) {
            Toast.makeText(activity, "Die Adresse im Heimnetz ist noch nicht bekannt.", Toast.LENGTH_LONG).show();
            return;
        }
        url = adresse;
        cast.setReceiverApplicationId(kennung);
        CastSession s = cast.getSessionManager().getCurrentCastSession();
        if (s != null && s.isConnected()) {
            new MediaRouteControllerDialog(optik()).show();
            return;
        }
        if (offen != null && offen.isShowing()) return;
        final List<MediaRouter.RouteInfo> ziele = new ArrayList<>();
        final ArrayAdapter<String> liste = new ArrayAdapter<>(optik(), android.R.layout.simple_list_item_1, new ArrayList<>());
        final MediaRouter router = MediaRouter.getInstance(activity);
        final MediaRouteSelector auswahl = cast.getMergedSelector();
        if (auswahl == null) return;
        final AlertDialog d = new AlertDialog.Builder(optik())
                .setTitle("Fernseher auswählen")
                .setAdapter(liste, (x, i) -> { if (i < ziele.size()) ziele.get(i).select(); })
                .setNegativeButton("Abbrechen", null)
                .create();
        final MediaRouter.Callback horcher = new MediaRouter.Callback() {
            @Override public void onRouteAdded(MediaRouter r, MediaRouter.RouteInfo i) { fuelle(r, auswahl, ziele, liste); }
            @Override public void onRouteRemoved(MediaRouter r, MediaRouter.RouteInfo i) { fuelle(r, auswahl, ziele, liste); }
            @Override public void onRouteChanged(MediaRouter r, MediaRouter.RouteInfo i) { fuelle(r, auswahl, ziele, liste); }
        };
        router.addCallback(auswahl, horcher, MediaRouter.CALLBACK_FLAG_PERFORM_ACTIVE_SCAN);
        fuelle(router, auswahl, ziele, liste);
        d.setOnDismissListener(x -> {
            router.removeCallback(horcher);
            if (offen == d) offen = null;
        });
        offen = d;
        d.show();
        activity.getWindow().getDecorView().postDelayed(() -> {
            if (d.isShowing() && ziele.isEmpty()) d.setTitle("Kein Fernseher gefunden. Ist er an und im selben WLAN? VPN aus?");
        }, 9000);
    }

    private static void fuelle(MediaRouter router, MediaRouteSelector auswahl, List<MediaRouter.RouteInfo> ziele, ArrayAdapter<String> liste) {
        ziele.clear();
        liste.clear();
        for (MediaRouter.RouteInfo r : router.getRoutes()) {
            if (r.isDefaultOrBluetooth() || !r.isEnabled() || !r.matchesSelector(auswahl)) continue;
            ziele.add(r);
            liste.add(r.getName());
        }
        liste.notifyDataSetChanged();
    }

    private void schicken(CastSession s) {
        try {
            s.sendMessage(KANAL, new JSONObject().put("seite", url).toString())
                    .setResultCallback(r -> AppLog.INSTANCE.add("Google Cast: Adresse geschickt, " + (r.isSuccess() ? "angekommen" : "nicht angekommen (" + r.getStatusCode() + ")")));
        } catch (JSONException | RuntimeException e) {
            AppLog.INSTANCE.add("Google Cast: " + e);
        }
        stand(true, s);
    }

    private void stand(boolean an, CastSession s) {
        String name = s != null && s.getCastDevice() != null ? s.getCastDevice().getFriendlyName() : "";
        MainActivity.js("window.castVomHandy&&castVomHandy(" + an + "," + JSONObject.quote(name == null ? "" : name) + ")");
    }

    void ende() {
        if (offen != null) offen.dismiss();
        cast.getSessionManager().removeSessionManagerListener(hoerer, CastSession.class);
    }

    private ContextThemeWrapper optik() {
        return new ContextThemeWrapper(activity, androidx.appcompat.R.style.Theme_AppCompat);
    }
}
