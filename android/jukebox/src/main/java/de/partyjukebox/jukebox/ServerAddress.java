package de.partyjukebox.jukebox;

import android.content.Context;
import android.content.SharedPreferences;
import android.net.Uri;

import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.net.ConnectException;
import java.net.HttpURLConnection;
import java.net.MalformedURLException;
import java.net.SocketTimeoutException;
import java.net.URL;
import java.net.UnknownHostException;
import java.nio.charset.StandardCharsets;
import java.util.Locale;

/** Gespeicherte Add-on-Adresse und Verbindungstest (/config.js). */
final class ServerAddress {

    private static final String PREFS = "party_jukebox";
    static final String KEY_ADDRESS = "address", KEY_REMOTE = "remote";

    private ServerAddress() { }

    static SharedPreferences prefs(Context c) {
        return c.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
    }

    /** Gespeicherte Basisadresse (ohne Seite, ohne "/" am Ende) oder "" wenn noch nicht eingerichtet. */
    static String get(Context c) {
        return prefs(c).getString(KEY_ADDRESS, "");
    }

    /**
     * Eingabe vereinheitlichen: "http://" ergänzen, Seitennamen und "/" am Ende entfernen,
     * bei reiner Host-Angabe ohne Port :8099 anhängen.
     */
    static String normalize(String input) {
        if (input == null) return "";
        String s = input.trim().replace(" ", "");
        if (s.isEmpty()) return "";
        if (!s.toLowerCase(Locale.ROOT).matches("^https?://.*")) s = "http://" + s;
        s = stripSlashes(s);
        String lower = s.toLowerCase(Locale.ROOT);
        String[] pages = {"/jukebox.html", "/tv.html", "/party.html", "/start.html", "/index.html"};
        for (String p : pages) {
            if (lower.endsWith(p)) {
                s = stripSlashes(s.substring(0, s.length() - p.length()));
                break;
            }
        }
        Uri u = Uri.parse(s);
        String path = u.getPath();
        if ("http".equalsIgnoreCase(u.getScheme()) && u.getPort() == -1
                && (path == null || path.isEmpty()) && u.getHost() != null && !u.getHost().isEmpty()) {
            s = s + ":8099";
        }
        return s;
    }

    private static String stripSlashes(String s) {
        while (s.endsWith("/")) s = s.substring(0, s.length() - 1);
        return s;
    }

    /**
     * Jukester: Startadresse zur gespeicherten Angabe. Mit https oder einem Pfad ist es die Internetadresse
     * (z. B. https://name.example.org/quiz), sonst das Musikquiz auf demselben Rechner im WLAN (Port 8067).
     */
    static String quizBase(String address) {
        Uri u = Uri.parse(address);
        if (!isRemote(address)) return "http://" + u.getHost() + ":8067";
        String path = u.getPath();
        return "https://" + u.getEncodedAuthority() + (path == null || path.isEmpty() ? "/quiz" : stripSlashes(path));
    }

    static boolean isRemote(String address) {
        Uri u = Uri.parse(address);
        String path = u.getPath();
        return "https".equalsIgnoreCase(u.getScheme()) || path != null && !path.isEmpty() && !path.equals("/");
    }

    /** Antwortet dort Jukester? Nicht im UI-Thread aufrufen! */
    static boolean pingQuiz(String base, int wait) {
        HttpURLConnection c = null;
        try {
            c = (HttpURLConnection) new URL(base + "/api/ping").openConnection();
            c.setConnectTimeout(wait);
            c.setReadTimeout(Math.max(wait, 3000));
            c.setUseCaches(false);
            return c.getResponseCode() == 200 && readAll(c.getInputStream()).contains("\"quiz\":1");
        } catch (Exception e) {
            return false;
        } finally {
            if (c != null) c.disconnect();
        }
    }

    /** Verbindungstest der Jukester-App für eine Internetadresse, sonst der normale Test. */
    static Result test(String base, boolean quiz) {
        if (!quiz || !isRemote(base)) return test(base);
        String q = quizBase(base);
        return pingQuiz(q, 6000) ? new Result(true, "✓ Jukester gefunden: " + q)
                : new Result(false, "Unter " + q + " antwortet Jukester nicht. Ist der Zugang von außen eingerichtet?");
    }

    /** Jukester für unterwegs: Internetadresse, z. B. https://name.example.org/quiz, oder "". Die Seite meldet sie zu Hause selbst. */
    static String remote(Context c) {
        return prefs(c).getString(KEY_REMOTE, "");
    }

    /** Gibt es irgendeine Adresse? */
    static boolean ready(Context c, boolean quiz) {
        return !get(c).isEmpty() || quiz && !remote(c).isEmpty();
    }

    /**
     * Seite, die diese App zeigt. Jukester: zu Hause direkt über das WLAN, unterwegs über die Internetadresse.
     * Nicht im UI-Thread aufrufen, wenn quiz (fragt nach, ob Jukester im WLAN antwortet).
     */
    static String page(Context c, boolean quiz) {
        String home = get(c), away = remote(c);
        if (!quiz) return home + "/jukebox.html";
        if (away.isEmpty()) return quizBase(home) + "/";
        if (!home.isEmpty() && pingQuiz(quizBase(home), 1500)) return quizBase(home) + "/";
        return away + "/";
    }

    /**
     * Jukester-App: sucht das Add-on selbst im WLAN, damit niemand eine Adresse tippen muss.
     * Fragt alle 254 Geräte des eigenen Netzes gleichzeitig, wer auf Port 8067 als Jukester antwortet.
     * Nicht im UI-Thread aufrufen! Ergebnis: Adresse von JUKEIT (Port 8099) oder "".
     */
    static String find() {
        java.util.LinkedHashSet<String> nets = new java.util.LinkedHashSet<>();
        try {
            for (java.net.NetworkInterface n : java.util.Collections.list(java.net.NetworkInterface.getNetworkInterfaces())) {
                if (!n.isUp() || n.isLoopback() || n.isPointToPoint()) continue;   // kein VPN, kein Mobilfunk
                for (java.net.InetAddress a : java.util.Collections.list(n.getInetAddresses())) {
                    String ip = a.getHostAddress();
                    if (a instanceof java.net.Inet4Address && a.isSiteLocalAddress() && ip != null) nets.add(ip.substring(0, ip.lastIndexOf('.') + 1));
                }
            }
        } catch (Exception ignored) {
            return "";
        }
        for (int wait : new int[]{700, 2000}) {
            for (String net : nets) {
                final java.util.concurrent.atomic.AtomicReference<String> hit = new java.util.concurrent.atomic.AtomicReference<>("");
                java.util.concurrent.ExecutorService pool = java.util.concurrent.Executors.newFixedThreadPool(64);
                for (int i = 1; i < 255; i++) {
                    final String host = net + i;
                    pool.execute(() -> {
                        if (hit.get().isEmpty() && isQuiz(host, wait)) hit.compareAndSet("", "http://" + host + ":8099");
                    });
                }
                pool.shutdown();
                try {
                    while (!pool.awaitTermination(100, java.util.concurrent.TimeUnit.MILLISECONDS) && hit.get().isEmpty()) { /* warten */ }
                } catch (InterruptedException e) {
                    return "";
                }
                pool.shutdownNow();
                if (!hit.get().isEmpty()) return hit.get();
            }
        }
        return "";
    }

    private static boolean isQuiz(String host, int wait) {
        return pingQuiz("http://" + host + ":8067", wait);
    }

    /** Ergebnis eines Verbindungstests. */
    static final class Result {
        final boolean ok;
        final String message;

        Result(boolean ok, String message) {
            this.ok = ok;
            this.message = message;
        }
    }

    /** Prüft per HTTP, ob unter der Adresse das JUKEIT-Add-on antwortet. Nicht im UI-Thread aufrufen! */
    static Result test(String base) {
        HttpURLConnection c = null;
        try {
            URL url = new URL(base + "/config.js");
            c = (HttpURLConnection) url.openConnection();
            c.setConnectTimeout(5000);
            c.setReadTimeout(5000);
            c.setUseCaches(false);
            c.setInstanceFollowRedirects(true);
            int code = c.getResponseCode();
            if (code != 200) {
                return new Result(false, "Server antwortet, aber /config.js liefert HTTP " + code
                        + ". Ist das die Adresse des JUKEIT-Add-ons (Port 8099)?");
            }
            String body = readAll(c.getInputStream());
            int i = body.indexOf("window.PJ=");
            if (i < 0) {
                return new Result(false, "Antwort erhalten, aber das ist kein JUKEIT-Add-on.");
            }
            String name = "JUKEIT";
            boolean maToken = true;
            try {
                String json = body.substring(i + "window.PJ=".length()).trim();
                if (json.endsWith(";")) json = json.substring(0, json.length() - 1);
                JSONObject o = new JSONObject(json);
                name = o.optString("name", name);
                maToken = o.optBoolean("maToken", true);
            } catch (Exception ignored) {
                // Name ist nur Zierde – Test gilt trotzdem als erfolgreich
            }
            String msg = "✓ Verbunden mit „" + name + "“.";
            if (!maToken) {
                msg += "\nHinweis: Im Add-on ist noch kein Music-Assistant-Token eingetragen.";
            }
            return new Result(true, msg);
        } catch (UnknownHostException e) {
            String host = Uri.parse(base).getHost();
            return new Result(false, "Name „" + host + "“ nicht gefunden. Bitte die IP-Adresse von Home Assistant verwenden.");
        } catch (SocketTimeoutException e) {
            return new Result(false, "Zeitüberschreitung. Stimmt die Adresse, ist das Add-on gestartet?");
        } catch (ConnectException e) {
            return new Result(false, "Verbindung abgelehnt. Läuft das Add-on, ist der Port (8099) richtig?");
        } catch (MalformedURLException e) {
            return new Result(false, "Ungültige Adresse.");
        } catch (Exception e) {
            return new Result(false, "Fehler: " + e.getClass().getSimpleName()
                    + (e.getMessage() != null ? " – " + e.getMessage() : ""));
        } finally {
            if (c != null) c.disconnect();
        }
    }

    private static String readAll(InputStream in) throws java.io.IOException {
        try (InputStream is = in) {
            ByteArrayOutputStream out = new ByteArrayOutputStream();
            byte[] buf = new byte[4096];
            int n;
            while ((n = is.read(buf)) > 0 && out.size() < 65536) out.write(buf, 0, n);
            return new String(out.toByteArray(), StandardCharsets.UTF_8);
        }
    }
}
