package de.partyjukebox.jukebox;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Context;
import android.content.pm.PackageInfo;
import android.content.pm.PackageManager;
import android.content.pm.Signature;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.text.InputType;
import android.view.Gravity;
import android.view.View;
import android.view.WindowManager;
import android.view.inputmethod.InputMethodManager;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

import org.json.JSONObject;

import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.Inet4Address;
import java.net.InetAddress;
import java.net.InetSocketAddress;
import java.net.NetworkInterface;
import java.net.Socket;
import java.net.URL;
import java.util.Arrays;
import java.util.Collections;
import java.util.LinkedHashSet;
import java.util.Set;
import java.util.TreeSet;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeUnit;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/*
 * Lernkarte: Jukester auf den Fernseher bringen
 * 1. Fernseher im WLAN suchen: Wer hat Port 5555 offen? (Das ist er nur, wenn dort das Debugging an ist.)
 * 2. Verbinden – am Fernseher erscheint die Frage „Debugging zulassen?“.
 * 3. Jukester-TV aus dem GitHub-Repo laden, prüfen, dass sie denselben Schlüssel trägt wie diese App, hinüberkopieren, installieren.
 * 4. Mit Adresse und Raum starten. Der Fernseher ist damit gleich im Spiel, ohne dass dort jemand tippt.
 */
public class TvActivity extends Activity {

    /** Link aus der Spielseite: Adresse der Fernseher-Seite, Raum und Schlüssel */
    static final Pattern LINK = Pattern.compile("(https?://[\\w.-]+(?::\\d+)?(?:/[\\w./-]*?)?)/tv#raum=([A-Z]{4})&k=([\\w-]{8,60})");
    private static final String PKG = "de.partyjukebox.jukester", TMP = "/data/local/tmp/jukester.apk",
            REPO = "https://raw.githubusercontent.com/pivlersmom/party-jukebox/main/party_jukebox/www/apk/";
    private static final int PORT = 5555;

    private LinearLayout box, list;
    private TextView status;
    private EditText ip;
    private String address = "", room = "", key = "";
    private volatile Adb adb;
    private boolean busy;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        Matcher m = LINK.matcher(String.valueOf(getIntent().getStringExtra("url")));
        if (!m.matches()) {
            finish();
            return;
        }
        room = m.group(2);
        key = m.group(3);
        // Im WLAN merkt sich der Fernseher den Rechner, unterwegs die Internetadresse
        String base = m.group(1);
        address = base.startsWith("http://") ? "http://" + Uri.parse(base).getHost() + ":8099" : base;
        build();
        search();
    }

    // ------------------------------------------------------------------ Oberfläche

    private void build() {
        box = new LinearLayout(this);
        box.setOrientation(LinearLayout.VERTICAL);
        int p = dp(24);
        box.setPadding(p, p, p, p);
        ScrollView s = new ScrollView(this);
        s.setBackgroundColor(color(R.color.pj_bg));
        s.addView(box);
        setContentView(s);

        text("App auf den Fernseher bringen", 26, R.color.pj_text, true, 8);
        text("Geht mit Android TV, Google TV und Fire TV, zum Beispiel Sony. Samsung und LG können keine Android-Apps.", 16, R.color.pj_text_dim, false, 8);
        text("Am Fernseher einmal einschalten", 19, R.color.pj_text, true, 22);
        text("1. Einstellungen → System → Info öffnen und siebenmal auf „Build“ drücken.\n"
                + "2. Zurück, dann „Entwickleroptionen“ öffnen.\n"
                + "3. „USB-Debugging“ oder „ADB-Debugging“ einschalten.\n"
                + "4. Handy und Fernseher müssen im selben WLAN sein, VPN am Handy aus.", 16, R.color.pj_text_dim, false, 8);
        status = text("", 18, R.color.pj_text, false, 22);
        list = new LinearLayout(this);
        list.setOrientation(LinearLayout.VERTICAL);
        box.addView(list, full(8));
        button(box, "Nochmal suchen", false, v -> search());

        text("Nicht gefunden? IP-Adresse des Fernsehers eintragen, sie steht dort in den Netzwerk-Einstellungen:", 16, R.color.pj_text_dim, false, 24);
        ip = new EditText(this);
        ip.setBackgroundResource(R.drawable.bg_input);
        ip.setHint("192.168.x.x");
        ip.setHintTextColor(color(R.color.pj_text_dim));
        ip.setTextColor(color(R.color.pj_text));
        ip.setTextSize(18);
        ip.setSingleLine(true);
        ip.setInputType(InputType.TYPE_CLASS_PHONE);
        ip.setPadding(dp(14), dp(14), dp(14), dp(14));
        box.addView(ip, full(8));
        button(box, "Verbinden", false, v -> {
            String h = ip.getText().toString().trim();
            if (!h.matches("\\d{1,3}(\\.\\d{1,3}){3}")) {
                show("Das ist keine IP-Adresse.", R.color.pj_err);
                return;
            }
            InputMethodManager imm = (InputMethodManager) getSystemService(Context.INPUT_METHOD_SERVICE);
            if (imm != null) imm.hideSoftInputFromWindow(ip.getWindowToken(), 0);
            connect(h);
        });
        button(box, "Zurück zum Spiel", false, v -> finish());
    }

    private TextView text(String t, int size, int color, boolean bold, int top) {
        TextView v = new TextView(this);
        v.setText(t);
        v.setTextSize(size);
        v.setTextColor(color(color));
        v.setLineSpacing(0, 1.15f);
        if (bold) v.setTypeface(v.getTypeface(), android.graphics.Typeface.BOLD);
        box.addView(v, full(top));
        return v;
    }

    private void button(LinearLayout to, String t, boolean main, View.OnClickListener l) {
        Button b = new Button(this);
        b.setText(t);
        b.setAllCaps(false);
        b.setTextSize(17);
        b.setGravity(Gravity.CENTER);
        b.setTextColor(main ? 0xFFFFFFFF : color(R.color.pj_text));
        b.setBackgroundResource(main ? R.drawable.bg_button_primary : R.drawable.bg_button);
        b.setMinHeight(dp(52));
        b.setOnClickListener(l);
        to.addView(b, full(10));
    }

    private LinearLayout.LayoutParams full(int top) {
        LinearLayout.LayoutParams l = new LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT);
        l.topMargin = dp(top);
        return l;
    }

    private int dp(int v) {
        return Math.round(v * getResources().getDisplayMetrics().density);
    }

    @SuppressWarnings("deprecation")
    private int color(int id) {
        return Build.VERSION.SDK_INT >= 23 ? getColor(id) : getResources().getColor(id);
    }

    private void show(String t, int color) {
        runOnUiThread(() -> {
            if (isFinishing()) return;
            status.setTextColor(color(color));
            status.setText(t);
        });
    }

    // ------------------------------------------------------------------ 1. Suchen

    private void search() {
        if (busy) return;
        busy = true;
        list.removeAllViews();
        show("Fernseher wird gesucht …", R.color.pj_text);
        new Thread(() -> {
            final Set<String> found = scan();
            runOnUiThread(() -> {
                busy = false;
                if (isFinishing()) return;
                if (found.isEmpty()) {
                    show("Noch kein Fernseher gefunden. Ist das Debugging dort eingeschaltet? Schalte ein VPN am Handy aus. In einem Gäste-WLAN sehen sich die Geräte oft nicht.", R.color.pj_text);
                    return;
                }
                show("Gefunden. Tippe auf den Fernseher:", R.color.pj_ok);
                for (String h : found) button(list, "Gerät " + h, true, v -> connect(h));
            });
        }, "tv-suche").start();
    }

    /**
     * Welche Adresse bekommt der Fernseher? Die im WLAN nur, wenn er wirklich im selben Netz steht wie Jukester.
     * Mit VPN sieht das Handy das Heimnetz auch unterwegs, der Fernseher dort aber nicht.
     */
    private String addressFor(String tv) throws IOException {
        if (!address.startsWith("http://")) return address;
        String home = Uri.parse(address).getHost();
        boolean same = home != null && home.contains(".") && tv.substring(0, tv.lastIndexOf('.')).equals(home.substring(0, home.lastIndexOf('.')));
        String away = ServerAddress.remote(this);
        if (same && (!vpn() || away.isEmpty())) return address;
        if (away.isEmpty()) throw new IOException("Der Fernseher erreicht Jukester bei dir zu Hause nicht. Trag zuerst in den Spieleinstellungen unter „Fernseher bei Freunden“ deine Internetadresse ein.");
        return away;
    }

    private static boolean vpn() {
        try {
            for (NetworkInterface n : Collections.list(NetworkInterface.getNetworkInterfaces())) {
                if (n.isUp() && !n.isLoopback() && n.getName().matches("(tun|wg|ppp).*")) return true;
            }
        } catch (Exception ignored) { }
        return false;
    }

    private static Set<String> scan() {
        Set<String> nets = new LinkedHashSet<>();
        try {
            for (NetworkInterface n : Collections.list(NetworkInterface.getNetworkInterfaces())) {
                if (!n.isUp() || n.isLoopback() || n.isPointToPoint()) continue;   // kein VPN, kein Mobilfunk
                for (InetAddress a : Collections.list(n.getInetAddresses())) {
                    String h = a.getHostAddress();
                    if (a instanceof Inet4Address && a.isSiteLocalAddress() && h != null) nets.add(h.substring(0, h.lastIndexOf('.') + 1));
                }
            }
        } catch (Exception ignored) { }
        final Set<String> hit = Collections.synchronizedSet(new TreeSet<>());
        for (String net : nets) {
            ExecutorService pool = Executors.newFixedThreadPool(64);
            for (int i = 1; i < 255; i++) {
                final String h = net + i;
                pool.execute(() -> {
                    try (Socket s = new Socket()) {
                        s.connect(new InetSocketAddress(h, PORT), 900);
                        hit.add(h);
                    } catch (IOException ignored) { }
                });
            }
            pool.shutdown();
            try {
                pool.awaitTermination(15, TimeUnit.SECONDS);
            } catch (InterruptedException e) {
                return hit;
            }
        }
        return hit;
    }

    // ------------------------------------------------------------------ 2. Verbinden

    private void connect(final String host) {
        if (busy) return;
        busy = true;
        show("Verbinde …", R.color.pj_text);
        new Thread(() -> {
            try {
                close();
                final Adb a = Adb.connect(host, PORT, Adb.key(new File(getFilesDir(), "adb.key")), () ->
                        show("Schau auf den Fernseher: Dort steht jetzt „Debugging zulassen?“. Bestätige das mit OK.", R.color.pj_ok));
                adb = a;
                final String name = a.model.isEmpty() ? host : a.model;
                String f = a.shell("pm list features");
                final boolean tv = f.contains("android.software.leanback") || f.contains("amazon.hardware.fire_tv") || f.contains("android.hardware.type.television");
                runOnUiThread(() -> {
                    busy = false;
                    if (isFinishing()) return;
                    show("Verbunden mit „" + name + "“.", R.color.pj_ok);
                    new AlertDialog.Builder(this)
                            .setTitle("Jukester installieren?")
                            .setMessage((tv ? "" : "Das sieht nicht nach einem Fernseher aus.\n\n") + "Jukester kommt auf „" + name + "“ und öffnet dort euer Spiel.")
                            .setPositiveButton("Installieren", (d, w) -> install(a, name, host))
                            .setNegativeButton("Abbrechen", null)
                            .show();
                });
            } catch (Adb.NeedsPairing e) {
                done("Dieser Fernseher verlangt eine Kopplung mit Code („Drahtloses Debugging“). Das kann die App noch nicht. Schalte dort stattdessen „USB-Debugging“ ein und versuche es nochmal.");
            } catch (Adb.NotAllowed e) {
                done("Am Fernseher wurde nicht zugestimmt. Tippe nochmal auf das Gerät und bestätige dort die Frage.");
            } catch (Exception e) {
                done("Keine Verbindung zu " + host + ". Ist das Debugging am Fernseher eingeschaltet?");
            }
        }, "tv-verbinden").start();
    }

    private void done(String error) {
        close();
        show(error, R.color.pj_err);
        runOnUiThread(() -> busy = false);
    }

    // ------------------------------------------------------------------ 3. Installieren und 4. starten

    private void install(final Adb a, final String name, final String host) {
        if (busy) return;
        busy = true;
        new Thread(() -> {
            File apk = new File(getCacheDir(), "jukester-tv.apk");
            try {
                show("Einen Moment …", R.color.pj_text);
                String to = addressFor(host);
                Matcher m = Pattern.compile("versionCode=(\\d+)").matcher(a.shell("dumpsys package " + PKG + " | grep versionCode"));
                long there = m.find() ? Long.parseLong(m.group(1)) : 0;
                download(REPO + "versions.json", apk, null);
                long fresh = new JSONObject(read(apk)).getJSONObject("jukester").getLong("code");
                if (there < fresh) {
                    download(REPO + "Jukester-TV.apk", apk, "Jukester wird geladen");
                    if (!sameSigner(apk)) throw new IOException("Die geladene App ist nicht echt und wurde verworfen.");
                    a.push(apk, TMP, (n, all) -> show("Jukester wird übertragen … " + n * 100 / Math.max(1, all) + " %", R.color.pj_text));
                    show("Jukester wird installiert. Fragt der Fernseher nach, dort zustimmen.", R.color.pj_text);
                    String r = a.shell("pm install -r " + TMP + " 2>&1");
                    a.shell("rm -f " + TMP);
                    if (!r.contains("Success")) throw new IOException(r.contains("UPDATE_INCOMPATIBLE")
                            ? "Dort ist schon ein anderes Jukester installiert. Lösche es am Fernseher und versuche es nochmal." : "Der Fernseher hat die App abgelehnt: " + r);
                }
                // Alle Werte sind vorher geprüft (LINK), es kann nichts anderes in den Befehl geraten
                String r = a.shell("am start -n " + PKG + "/de.partyjukebox.tv.AddressActivity --es adresse '" + to + "' --es raum " + room + " --es k '" + key + "' 2>&1");
                if (r.contains("Error") || r.contains("Exception")) throw new IOException("Jukester ist installiert, ließ sich aber nicht öffnen. Öffne es am Fernseher von Hand.");
                runOnUiThread(() -> {
                    busy = false;
                    if (isFinishing()) return;
                    list.removeAllViews();
                    show("Fertig! Jukester läuft auf „" + name + "“ und ist mit eurem Spiel verbunden.\n\nTipp: Nach dem Spielen das Debugging wieder ausschalten.", R.color.pj_ok);
                    button(list, "Zurück zum Spiel", true, v -> finish());
                    button(list, "Debugging am Fernseher ausschalten", false, v -> askOff(a));
                });
            } catch (Exception e) {
                done(e.getMessage() == null || e.getMessage().isEmpty() ? "Das hat nicht geklappt (" + e.getClass().getSimpleName() + ")." : e.getMessage());
            } finally {
                apk.delete();
            }
        }, "tv-installieren").start();
    }

    private void askOff(final Adb a) {
        new AlertDialog.Builder(this)
                .setTitle("Debugging ausschalten?")
                .setMessage("Richtig bei Freunden. Bei deinem eigenen Fernseher nur, wenn ihn nicht Home Assistant über ADB steuert.")
                .setPositiveButton("Ausschalten", (d, w) -> new Thread(() -> {
                    try {
                        a.shell("settings put global adb_enabled 0");
                    } catch (IOException ignored) {
                        // Die Verbindung bricht dabei ab, das ist richtig so
                    }
                    show("Das Debugging am Fernseher ist aus. Jukester läuft weiter.", R.color.pj_ok);
                }, "tv-aus").start())
                .setNegativeButton("Lassen", null)
                .show();
    }

    private void download(String url, File to, String text) throws IOException {
        HttpURLConnection c = (HttpURLConnection) new URL(url).openConnection();
        try {
            c.setConnectTimeout(10_000);
            c.setReadTimeout(20_000);
            c.setUseCaches(false);
            if (c.getResponseCode() != 200) throw new IOException("Jukester ließ sich nicht laden (HTTP " + c.getResponseCode() + ").");
            long all = c.getContentLength(), n = 0;
            try (InputStream i = c.getInputStream(); OutputStream o = new FileOutputStream(to)) {
                byte[] b = new byte[32768];
                int r;
                while ((r = i.read(b)) > 0) {
                    o.write(b, 0, r);
                    n += r;
                    if (text != null) show(text + " … " + (all > 0 ? n * 100 / all + " %" : ""), R.color.pj_text);
                }
            }
        } catch (java.net.UnknownHostException | java.net.SocketTimeoutException e) {
            throw new IOException("Das Handy hat gerade kein Internet.");
        } finally {
            c.disconnect();
        }
    }

    private static String read(File f) throws IOException {
        byte[] b = new byte[(int) f.length()];
        try (java.io.DataInputStream i = new java.io.DataInputStream(new java.io.FileInputStream(f))) {
            i.readFully(b);
        }
        return new String(b, java.nio.charset.StandardCharsets.UTF_8);
    }

    /** Trägt die geladene App denselben Schlüssel wie diese hier? */
    @SuppressWarnings("deprecation")
    private boolean sameSigner(File apk) throws PackageManager.NameNotFoundException {
        PackageManager pm = getPackageManager();
        PackageInfo there = pm.getPackageArchiveInfo(apk.getPath(), PackageManager.GET_SIGNATURES);
        Signature[] mine = pm.getPackageInfo(getPackageName(), PackageManager.GET_SIGNATURES).signatures;
        return there != null && PKG.equals(there.packageName) && there.signatures != null && Arrays.equals(there.signatures, mine);
    }

    private void close() {
        Adb a = adb;
        adb = null;
        if (a != null) a.close();
    }

    @Override
    protected void onDestroy() {
        new Thread(this::close).start();
        super.onDestroy();
    }
}
