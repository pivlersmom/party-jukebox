package de.partyjukebox.tv;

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
    static final String KEY_ADDRESS = "address";
    static final String KEY_AUTOSTART = "autostart";

    private ServerAddress() { }

    static SharedPreferences prefs(Context c) {
        return c.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
    }

    /** Gespeicherte Basisadresse (ohne Seite, ohne "/" am Ende) oder "" wenn noch nicht eingerichtet. */
    static String get(Context c) {
        return prefs(c).getString(KEY_ADDRESS, "");
    }

    /** Jukester-App: noch keine Adresse? Dann die der JUKEIT-TV-App übernehmen, falls sie auf derselben Box eingerichtet ist. */
    static void adopt(Context c) {
        if (!get(c).isEmpty()) return;
        try (android.database.Cursor q = c.getContentResolver().query(AddressProvider.ADDRESS, null, null, null, null)) {
            if (q != null && q.moveToFirst()) {
                String a = q.getString(0);
                if (a != null && !a.isEmpty()) prefs(c).edit().putString(KEY_ADDRESS, a).apply();
            }
        } catch (Exception ignored) {
            // JUKEIT TV fehlt oder erlaubt es nicht – dann eben von Hand
        }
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

    /** Seite, die diese App zeigt: TV-Anzeige des Add-ons oder das Musikquiz (im WLAN oder über die Internetadresse). */
    static String page(Context c, boolean quiz) {
        String base = get(c);
        return quiz ? quizBase(base) + "/tv?app=1" : base + "/tv.html";
    }

    static boolean autostart(Context c) {
        return prefs(c).getBoolean(KEY_AUTOSTART, false);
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
        String[] pages = {"/tv.html", "/jukebox.html", "/party.html", "/start.html", "/index.html"};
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
