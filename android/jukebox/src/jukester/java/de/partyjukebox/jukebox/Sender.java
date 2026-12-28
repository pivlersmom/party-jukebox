package de.partyjukebox.jukebox;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.SharedPreferences;
import android.view.ContextThemeWrapper;
import android.view.View;
import android.view.ViewGroup;
import android.widget.ArrayAdapter;
import android.widget.TextView;
import android.widget.Toast;

import androidx.mediarouter.app.MediaRouteControllerDialog;
import androidx.mediarouter.media.MediaRouteSelector;
import androidx.mediarouter.media.MediaRouter;

import com.google.android.gms.cast.framework.CastContext;
import com.google.android.gms.cast.framework.CastSession;
import com.google.android.gms.cast.framework.SessionManagerListener;
import com.google.android.gms.common.ConnectionResult;
import com.google.android.gms.common.GoogleApiAvailability;

import org.json.JSONException;
import org.json.JSONObject;

import java.io.IOException;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;

/**
 * Bringt Jukester direkt aus der App auf den Fernseher. Eine Liste für zwei Wege:
 * Google Cast (Chromecast, Google TV) und der eingebaute Browser von Samsung und LG, siehe SmartTv.
 * Der Fernseher bekommt nur Raum, Schlüssel und die eigene Internetadresse und lädt das Spiel dann selbst.
 * Alles hier läuft auf dem Haupt-Thread, außer Suche und Steuerung von SmartTv.
 */
final class Sender {
    interface Stand {
        void verbunden(boolean an, String name);
    }

    /** Eine Zeile der Geräteliste, genau eins von beiden ist gesetzt */
    private static final class Ziel {
        final MediaRouter.RouteInfo cast;
        final SmartTv tv;

        Ziel(MediaRouter.RouteInfo cast, SmartTv tv) {
            this.cast = cast;
            this.tv = tv;
        }

        String name() {
            return cast != null ? cast.getName() : tv.name;
        }

        String weg() {
            return cast != null ? "Google Cast" : tv.art == SmartTv.Art.LG ? "LG, über den Browser" : "Samsung, über den Browser";
        }
    }

    private static final String KANAL = "urn:x-cast:jukester";
    private final Activity activity;
    private final Stand stand;
    private CastContext cast;
    private String raum = "";
    private String schluessel = "";
    private String basis = "";
    private String geschickt = "";
    private AlertDialog offen;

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
        // Ohne Google-Dienste (zum Beispiel Fire-Tablets) bleiben Samsung und LG
        try {
            if (GoogleApiAvailability.getInstance().isGooglePlayServicesAvailable(activity) != ConnectionResult.SUCCESS) return;
            cast = CastContext.getSharedInstance(activity.getApplicationContext());
            cast.getSessionManager().addSessionManagerListener(hoerer, CastSession.class);
        } catch (RuntimeException e) {
            cast = null;
        }
    }

    boolean da() {
        return true;
    }

    /** Kommt von der Spielseite, bei jedem neuen Raum und nach jedem Laden */
    void raum(String kennung, String raum, String schluessel, String basis) {
        if (kennung == null || !kennung.matches("[0-9A-F]{8}") || raum == null || !raum.matches("[A-Z]{4}")
                || schluessel == null || !schluessel.matches("[\\w-]{8,60}") || basis == null || !basis.matches("https://[\\w.-]+(:\\d+)?(/[\\w./-]*)?")) return;
        this.raum = raum;
        this.schluessel = schluessel;
        this.basis = basis;
        if (cast == null) return;
        cast.setReceiverApplicationId(kennung);
        CastSession s = sitzung();
        if (s != null) schicken(s);
    }

    /** Öffnet sofort die Geräteliste. Läuft schon etwas über Google Cast, zeigt Google hier „Streaming beenden“. */
    void waehlen() {
        if (sitzung() != null) {
            new MediaRouteControllerDialog(optik()).show();
            return;
        }
        if (offen != null && offen.isShowing()) return;
        final List<Ziel> ziele = new ArrayList<>();
        final ArrayAdapter<Ziel> liste = new ArrayAdapter<Ziel>(optik(), android.R.layout.simple_list_item_2, android.R.id.text1, ziele) {
            @Override
            public View getView(int i, View alt, ViewGroup eltern) {
                View v = super.getView(i, alt, eltern);
                ((TextView) v.findViewById(android.R.id.text1)).setText(getItem(i).name());
                ((TextView) v.findViewById(android.R.id.text2)).setText(getItem(i).weg());
                return v;
            }
        };
        final AlertDialog d = new AlertDialog.Builder(optik())
                .setTitle("Fernseher werden gesucht …")
                .setAdapter(liste, (x, i) -> nimm(ziele.get(i)))
                .setNegativeButton("Abbrechen", null)
                .setNeutralButton("Gerät fehlt?", (x, i) -> new AlertDialog.Builder(optik()).setTitle("Das hat die Suche gesehen")
                        .setMessage(android.text.TextUtils.join("\n\n", SmartTv.protokoll.toArray())).setPositiveButton("Schließen", null).show())
                .create();
        final MediaRouter router = cast == null ? null : MediaRouter.getInstance(activity);
        final MediaRouteSelector auswahl = cast == null ? null : cast.getMergedSelector();
        final MediaRouter.Callback horcher = new MediaRouter.Callback() {
            @Override public void onRouteAdded(MediaRouter r, MediaRouter.RouteInfo i) { castListe(r, auswahl, ziele, liste); }
            @Override public void onRouteRemoved(MediaRouter r, MediaRouter.RouteInfo i) { castListe(r, auswahl, ziele, liste); }
            @Override public void onRouteChanged(MediaRouter r, MediaRouter.RouteInfo i) { castListe(r, auswahl, ziele, liste); }
        };
        if (router != null && auswahl != null) {
            router.addCallback(auswahl, horcher, MediaRouter.CALLBACK_FLAG_PERFORM_ACTIVE_SCAN);
            castListe(router, auswahl, ziele, liste);
        }
        d.setOnDismissListener(x -> {
            if (router != null) router.removeCallback(horcher);
            if (offen == d) offen = null;
        });
        offen = d;
        d.show();
        new Thread(() -> {
            SmartTv.suche(tv -> activity.runOnUiThread(() -> {
                if (!d.isShowing()) return;
                ziele.add(new Ziel(null, tv));
                liste.notifyDataSetChanged();
            }));
            activity.runOnUiThread(() -> {
                if (d.isShowing()) d.setTitle(ziele.isEmpty() ? "Kein Fernseher gefunden. Ist er an und im selben WLAN? VPN aus?" : "Fernseher auswählen");
            });
        }, "tv-suche").start();
    }

    /** Google Cast steht oben, Samsung und LG darunter */
    private static void castListe(MediaRouter router, MediaRouteSelector auswahl, List<Ziel> ziele, ArrayAdapter<Ziel> liste) {
        List<Ziel> neu = new ArrayList<>();
        for (MediaRouter.RouteInfo r : router.getRoutes()) {
            if (!r.isDefaultOrBluetooth() && r.isEnabled() && r.matchesSelector(auswahl)) neu.add(new Ziel(r, null));
        }
        for (Ziel z : ziele) if (z.tv != null) neu.add(z);
        ziele.clear();
        ziele.addAll(neu);
        liste.notifyDataSetChanged();
    }

    private void nimm(Ziel z) {
        if (z.cast != null) {
            z.cast.select();
            return;
        }
        if (raum.isEmpty()) {
            Toast.makeText(activity, "Öffne zuerst ein Spiel.", Toast.LENGTH_LONG).show();
            return;
        }
        final SmartTv tv = z.tv;
        final String url = basis.replaceFirst("/+$", "") + "/tv#raum=" + raum + "&k=" + schluessel;
        final SharedPreferences merker = activity.getSharedPreferences("fernseher", Activity.MODE_PRIVATE);
        final AlertDialog d = new AlertDialog.Builder(optik()).setTitle(tv.name).setMessage("Jukester wird geöffnet …").setNegativeButton("Schließen", null).create();
        d.show();
        new Thread(() -> {
            String fehler = "", bericht = "";
            final int[] vorher = {zahl()}; // ein alter Fernseher kann sich zwischendurch abmelden
            try {
                bericht = tv.oeffne(url, new SmartTv.Helfer() {
                    @Override public String schluessel(String geraet) { return merker.getString(geraet, ""); }
                    @Override public void merke(String geraet, String k) { merker.edit().putString(geraet, k).apply(); }
                    @Override public void sagt(String text) { activity.runOnUiThread(() -> d.setMessage(text)); }
                    @Override public boolean angekommen(int ms) {
                        for (long bis = System.currentTimeMillis() + ms; System.currentTimeMillis() < bis; ) {
                            int n = zahl();
                            if (n > vorher[0]) return true;
                            vorher[0] = n;
                            android.os.SystemClock.sleep(400);
                        }
                        return false;
                    }
                    @Override public void bestaetigen() {
                        activity.runOnUiThread(() -> d.setMessage("Drück jetzt am Fernseher auf „Zulassen“ oder „Ja“. Das fragt er nur beim ersten Mal."));
                    }
                });
            } catch (SmartTv.Klartext e) {
                fehler = e.getMessage();
            } catch (IOException | RuntimeException e) {
                fehler = "Der Fernseher war nicht zu erreichen. (" + SmartTv.kurz(e) + ")";
            }
            final String f = fehler, gesehen = bericht;
            activity.runOnUiThread(() -> {
                if (activity.isFinishing()) return;
                if (!f.isEmpty()) {
                    if (d.isShowing()) d.setMessage(f);
                    else Toast.makeText(activity, f, Toast.LENGTH_LONG).show();
                    return;
                }
                if (!gesehen.isEmpty() && d.isShowing()) {
                    d.setMessage("Ist Jukester am Fernseher zu sehen? Dann kannst du das hier schließen.\n\nWenn nicht: Öffne dort den Internet-Browser, gib " + basis.replaceFirst("^https://", "").replaceFirst("/+$", "") + "/tv ein und tippe den Code hier unter „Fernseher“ ab.\n\nDas wurde versucht:\n" + gesehen);
                    return;
                }
                if (d.isShowing()) d.dismiss();
                Toast.makeText(activity, "Der Browser auf „" + tv.name + "“ öffnet sich. Kommt kein Ton, drück dort einmal OK.", Toast.LENGTH_LONG).show();
            });
        }, "tv-oeffnen").start();
    }

    /** Wie viele Fernseher sind im Spiel? Fragt die Spielseite, nur aus einem Hintergrund-Thread aufrufen. */
    private int zahl() {
        final int[] n = {0};
        final CountDownLatch fertig = new CountDownLatch(1);
        activity.runOnUiThread(() -> ((MainActivity) activity).fernseherZahl(t -> {
            try {
                n[0] = Integer.parseInt(t);
            } catch (NumberFormatException ignored) { }
            fertig.countDown();
        }));
        try {
            fertig.await(2, TimeUnit.SECONDS);
        } catch (InterruptedException ignored) { }
        return n[0];
    }

    void ende() {
        if (offen != null) offen.dismiss();
        if (cast != null) cast.getSessionManager().removeSessionManagerListener(hoerer, CastSession.class);
    }

    private ContextThemeWrapper optik() {
        return new ContextThemeWrapper(activity, androidx.appcompat.R.style.Theme_AppCompat);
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
