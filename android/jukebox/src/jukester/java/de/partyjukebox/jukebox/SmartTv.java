package de.partyjukebox.jukebox;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.io.BufferedInputStream;
import java.io.ByteArrayOutputStream;
import java.io.Closeable;
import java.io.DataInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.DatagramPacket;
import java.net.DatagramSocket;
import java.net.HttpURLConnection;
import java.net.Inet4Address;
import java.net.InetAddress;
import java.net.InetSocketAddress;
import java.net.NetworkInterface;
import java.net.Socket;
import java.net.SocketTimeoutException;
import java.net.URL;
import java.net.URLDecoder;
import java.nio.charset.StandardCharsets;
import java.security.SecureRandom;
import java.security.cert.X509Certificate;
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.TreeMap;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeUnit;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

import javax.net.ssl.SSLContext;
import javax.net.ssl.SSLSocket;
import javax.net.ssl.TrustManager;
import javax.net.ssl.X509TrustManager;

/**
 * Fernseher von Samsung und LG im selben WLAN finden und dort eine Seite im eingebauten Browser öffnen.
 * Diese Geräte haben kein Google Cast oder kennen Jukester dort nicht, lassen sich aber im WLAN fernsteuern.
 * Ohne Android-Klassen, damit sich alles am Computer prüfen lässt. Alles hier blockiert, also nie auf dem Haupt-Thread aufrufen.
 */
final class SmartTv {
    enum Art { SAMSUNG, LG }

    /** Merkt sich die Freigabe je Gerät und meldet, wann am Fernseher bestätigt werden muss */
    interface Helfer {
        String schluessel(String geraet);
        void merke(String geraet, String schluessel);
        void bestaetigen();
        void sagt(String text);
        /** Wartet höchstens so lange, bis sich ein neuer Fernseher im Spiel meldet */
        boolean angekommen(int ms);
    }

    interface Fund {
        void gefunden(SmartTv tv);
    }

    /** Fehler mit einem Text, der so angezeigt werden kann */
    static final class Klartext extends IOException {
        Klartext(String text) { super(text); }
    }

    private static final int ZUSAGE_MS = 45_000;
    final Art art;
    final String ip;
    final String name;
    final boolean mitSchluessel; // nur Samsung: neuere Geräte verlangen eine Freigabe

    SmartTv(Art art, String ip, String name, boolean mitSchluessel) {
        this.art = art;
        this.ip = ip;
        this.name = name;
        this.mitSchluessel = mitSchluessel;
    }

    // ------------------------------------------------------------------ Suchen

    /** Was die letzte Suche gesehen hat, zum Nachschauen, wenn ein Gerät fehlt */
    static final List<String> protokoll = Collections.synchronizedList(new ArrayList<>());

    /**
     * Sucht auf zwei Wegen: Rundruf im WLAN (schnell, kommt nicht immer an) und alle Adressen einzeln (dauert etwa zehn Sekunden).
     * Ruft fund je Gerät einmal auf, aus verschiedenen Threads.
     */
    static void suche(Fund fund) {
        protokoll.clear();
        List<String> eigene = eigeneAdressen();
        protokoll.add("Dieses Handy: " + (eigene.isEmpty() ? "kein WLAN gefunden" : eigene));
        final Map<String, String> namen = Collections.synchronizedMap(new TreeMap<>());
        final Set<String> schon = Collections.synchronizedSet(new HashSet<>()), da = Collections.synchronizedSet(new HashSet<>());
        final ExecutorService pool = Executors.newFixedThreadPool(128);
        for (final String ich : eigene) {
            pool.execute(() -> rundruf(ich, "urn:lge-com:service:webos-second-screen:1", (h, antwort) -> {
                String n = lgName(antwort);
                if (n != null) namen.put(h, n);
                if (schon.add("lg" + h)) pruefe(Art.LG, h, namen, da, fund);
            }));
            pool.execute(() -> rundruf(ich, "urn:samsung.com:device:RemoteControlReceiver:1", (h, antwort) -> {
                if (schon.add("sa" + h)) pruefe(Art.SAMSUNG, h, namen, da, fund);
            }));
        }
        for (String ich : eigene) {
            String netz = ich.substring(0, ich.lastIndexOf('.') + 1);
            for (int i = 1; i < 255; i++) {
                final String h = netz + i;
                if (h.equals(ich)) continue;
                pool.execute(() -> {
                    if (offen(h, 3001) && schon.add("lg" + h)) pruefe(Art.LG, h, namen, da, fund);
                });
                pool.execute(() -> {
                    if (offen(h, 8001) && schon.add("sa" + h)) pruefe(Art.SAMSUNG, h, namen, da, fund);
                });
            }
        }
        pool.shutdown();
        try {
            if (!pool.awaitTermination(40, TimeUnit.SECONDS)) pool.shutdownNow();
        } catch (InterruptedException e) {
            pool.shutdownNow();
        }
    }

    private static void pruefe(Art art, String h, Map<String, String> namen, Set<String> da, Fund fund) {
        SmartTv t = art == Art.LG ? lg(h, namen) : samsung(h, 8001);
        if (t != null && da.add(h)) fund.gefunden(t);
    }

    private static List<String> eigeneAdressen() {
        List<String> l = new ArrayList<>();
        try {
            for (NetworkInterface n : Collections.list(NetworkInterface.getNetworkInterfaces())) {
                if (!n.isUp() || n.isLoopback() || n.isPointToPoint()) continue; // kein VPN, kein Mobilfunk
                for (InetAddress a : Collections.list(n.getInetAddresses())) {
                    if (a instanceof Inet4Address && a.isSiteLocalAddress() && a.getHostAddress() != null) l.add(a.getHostAddress());
                }
            }
        } catch (IOException ignored) { }
        return l;
    }

    private static boolean offen(String host, int port) {
        try (Socket s = new Socket()) {
            s.connect(new InetSocketAddress(host, port), 2500); // unter einer Sekunde ginge ein einzelnes verlorenes Paket schon schief
            return true;
        } catch (IOException e) {
            return false;
        }
    }

    /** Samsung beschreibt sich selbst unter dieser Adresse */
    static SmartTv samsung(String host, int port) {
        try {
            JSONObject d = new JSONObject(hole("http://" + host + ":" + port + "/api/v2/")).optJSONObject("device");
            if (d == null || !d.optString("type").toLowerCase(Locale.ROOT).contains("samsung")) {
                protokoll.add(host + ": kein Samsung");
                return null;
            }
            protokoll.add(host + ": Samsung " + d.optString("modelName"));
            String n = d.optString("name").replaceFirst("^\\[\\w+]\\s*", "").trim();
            return new SmartTv(Art.SAMSUNG, host, n.isEmpty() ? "Samsung-Fernseher" : n, "true".equals(d.optString("TokenAuthSupport")));
        } catch (IOException | JSONException e) {
            protokoll.add(host + ", Samsung-Anschluss: " + kurz(e));
            return null;
        }
    }

    /** LG stellt sich auf eine Begrüßung hin vor, ohne dass man etwas bestätigen muss */
    static SmartTv lg(String host, Map<String, String> namen) {
        boolean webos = false;
        try (Leitung l = Leitung.lg(host, 4000)) {
            l.sende(new JSONObject().put("id", "hello").put("type", "hello").toString());
            try {
                JSONObject a = new JSONObject(l.lies(4000)), p = a.optJSONObject("payload");
                webos = p != null && p.optString("deviceOS").toLowerCase(Locale.ROOT).contains("webos");
                protokoll.add(host + ": LG über " + l.art + ", Antwort „" + a.optString("type") + "“" + (webos ? "" : ", aber kein webOS"));
            } catch (SocketTimeoutException e) {
                webos = true; // Die Verbindung an diesem Anschluss steht, nur die Vorstellung fehlt: sehr wahrscheinlich ein LG
                protokoll.add(host + ": wohl ein LG über " + l.art + ", stellt sich aber nicht vor");
            }
        } catch (IOException | JSONException e) {
            protokoll.add(host + ", LG-Anschluss: " + (e instanceof Klartext ? e.getMessage() : kurz(e)));
        }
        String n = namen.get(host);
        if (!webos && n == null) return null; // Wer auf den LG-Rundruf geantwortet hat, ist einer, auch wenn die Begrüßung nicht klappt
        String c = castName(host);
        if (n == null) n = namen.get(host);
        return new SmartTv(Art.LG, host, !c.isEmpty() ? c : n != null ? n : "LG-Fernseher", true);
    }

    /** Der Name, den der Fernseher auch in anderen Apps bei Google Cast zeigt */
    private static String castName(String host) {
        try {
            return new JSONObject(hole("http://" + host + ":8008/setup/eureka_info?params=name")).optString("name").trim();
        } catch (IOException | JSONException e) {
            return "";
        }
    }

    static String kurz(Throwable e) {
        StringBuilder b = new StringBuilder();
        for (int i = 0; e != null && i < 3; e = e.getCause(), i++) b.append(i == 0 ? "" : " / ").append(e.getClass().getSimpleName()).append(e.getMessage() == null ? "" : " " + e.getMessage());
        return b.length() > 130 ? b.substring(0, 130) + " …" : b.toString();
    }

    private static final Pattern LG_NAME = Pattern.compile("(?im)^DLNADeviceName\\.lge\\.com:\\s*(.+?)\\s*$");

    private interface Antwort {
        void von(String host, String text);
    }

    private static void rundruf(String ich, String wen, Antwort f) {
        try (DatagramSocket s = new DatagramSocket(new InetSocketAddress(ich, 0))) {
            byte[] q = ("M-SEARCH * HTTP/1.1\r\nHOST: 239.255.255.250:1900\r\nMAN: \"ssdp:discover\"\r\nMX: 2\r\nST: " + wen + "\r\n\r\n").getBytes(StandardCharsets.US_ASCII);
            InetSocketAddress alle = new InetSocketAddress(InetAddress.getByName("239.255.255.250"), 1900);
            byte[] b = new byte[4096];
            for (int mal = 0; mal < 3; mal++) {
                s.send(new DatagramPacket(q, q.length, alle));
                long bis = System.currentTimeMillis() + 3000;
                while (System.currentTimeMillis() < bis) {
                    s.setSoTimeout((int) Math.max(1, bis - System.currentTimeMillis()));
                    DatagramPacket p = new DatagramPacket(b, b.length);
                    try {
                        s.receive(p);
                    } catch (SocketTimeoutException still) {
                        break;
                    }
                    f.von(p.getAddress().getHostAddress(), new String(b, 0, p.getLength(), StandardCharsets.UTF_8));
                }
            }
        } catch (IOException e) {
            protokoll.add("Rundruf: " + kurz(e));
        }
    }

    static String lgName(String antwort) {
        Matcher m = LG_NAME.matcher(antwort);
        if (!m.find()) return null;
        try {
            String n = URLDecoder.decode(m.group(1), "UTF-8").replaceFirst("^\\[LG]\\s*", "").trim();
            return n.isEmpty() ? null : n;
        } catch (IOException | IllegalArgumentException e) {
            return null;
        }
    }

    // ------------------------------------------------------------------ Öffnen

    /** Leer, wenn alles klar ist. Sonst ein Bericht, denn Samsung sagt nicht verlässlich, ob die Seite wirklich aufging. */
    String oeffne(String url, Helfer h) throws IOException {
        try {
            if (art == Art.LG) {
                oeffneLg(url, h);
                return "";
            }
            return oeffneSamsung(url, h, mitSchluessel ? 8002 : 8001, mitSchluessel);
        } catch (JSONException e) {
            throw new Klartext("Der Fernseher hat etwas Unverständliches geantwortet.");
        } catch (SocketTimeoutException e) {
            throw new Klartext("Der Fernseher hat nicht geantwortet. Hast du dort auf „Zulassen“ gedrückt?");
        }
    }

    private void oeffneLg(String url, Helfer h) throws IOException, JSONException {
        String geraet = "lg-" + ip, alt = h.schluessel(geraet);
        try (Leitung l = Leitung.lg(ip, 6000)) {
            JSONObject p = new JSONObject().put("forcePairing", false).put("pairingType", "PROMPT")
                    .put("manifest", new JSONObject().put("manifestVersion", 1).put("appVersion", "1.0")
                            .put("permissions", new JSONArray().put("LAUNCH").put("LAUNCH_WEBAPP").put("CLOSE")));
            if (!alt.isEmpty()) p.put("client-key", alt);
            l.sende(new JSONObject().put("type", "register").put("id", "anmelden").put("payload", p).toString());
            boolean gefragt = false;
            while (true) {
                JSONObject a = new JSONObject(l.lies(gefragt ? ZUSAGE_MS : 10_000)), d = a.optJSONObject("payload");
                String t = a.optString("type");
                if ("registered".equals(t)) {
                    String k = d == null ? "" : d.optString("client-key");
                    if (!k.isEmpty() && !k.equals(alt)) h.merke(geraet, k);
                    break;
                }
                if ("error".equals(t)) {
                    if (!alt.isEmpty()) h.merke(geraet, "");
                    throw new Klartext("Am Fernseher wurde die Verbindung nicht erlaubt (" + a.optString("error") + ").");
                }
                if (d != null && "PROMPT".equals(d.optString("pairingType")) && !gefragt) {
                    gefragt = true;
                    h.bestaetigen();
                }
            }
            l.sende(new JSONObject().put("type", "request").put("id", "oeffnen").put("uri", "ssap://system.launcher/open")
                    .put("payload", new JSONObject().put("target", url)).toString());
            while (true) {
                JSONObject a = new JSONObject(l.lies(12_000));
                if (!"oeffnen".equals(a.optString("id"))) continue;
                JSONObject d = a.optJSONObject("payload");
                if ("error".equals(a.optString("type")) || d != null && !d.optBoolean("returnValue", true))
                    throw new Klartext("Der LG konnte den Browser nicht öffnen (" + a.optString("error", "ohne Grund") + ").");
                return;
            }
        }
    }

    // Der Internet-Browser heißt je nach Baujahr anders: bis 2019, ab 2020, ab 2022
    private static final String[] BROWSER = {"3201907018784", "3202010022079", "org.tizen.browser"};

    private String oeffneSamsung(String url, Helfer h, int port, boolean tls) throws IOException, JSONException {
        StringBuilder b = new StringBuilder("Verbindung ");
        String geraet = "samsung-" + ip, alt = h.schluessel(geraet);
        // name=Jukester in Base64, so steht es in der Frage am Fernseher
        String pfad = "/api/v2/channels/samsung.remote.control?name=SnVrZXN0ZXI=" + (alt.isEmpty() ? "" : "&token=" + alt);
        try (Leitung l = new Leitung(ip, port, tls ? 1 : 0, pfad, 6000)) {
            if (alt.isEmpty()) h.bestaetigen();
            while (true) {
                JSONObject a = new JSONObject(l.lies(ZUSAGE_MS));
                String e = a.optString("event");
                if ("ms.channel.connect".equals(e)) {
                    JSONObject d = a.optJSONObject("data");
                    String k = d == null ? "" : d.optString("token");
                    if (k.matches("[\\w-]+") && !k.equals(alt)) h.merke(geraet, k);
                    break;
                }
                if ("ms.channel.unauthorized".equals(e) || "ms.channel.timeOut".equals(e)) {
                    if (!alt.isEmpty()) h.merke(geraet, "");
                    throw new Klartext("Am Samsung wurde die Verbindung nicht erlaubt. Dort hilft: Einstellungen, Allgemein, Externe Geräte, Geräteverbindungs-Manager, Geräteliste. Lösche „Jukester“ und versuch es noch einmal.");
                }
            }
            b.append("steht.");
            String da = "";
            for (String n : BROWSER) {
                String z = zustand(n);
                b.append("\n").append(n).append(": ").append(z);
                if (!z.equals("fehlt") && da.isEmpty()) da = n;
            }
            // 1. Ältere Geräte (bis 2019) nehmen die Adresse gleich mit
            if (da.isEmpty() || da.equals("org.tizen.browser")) {
                l.sende(new JSONObject().put("method", "ms.channel.emit").put("params", new JSONObject()
                        .put("event", "ed.apps.launch").put("to", "host")
                        .put("data", new JSONObject().put("appId", "org.tizen.browser").put("action_type", "NATIVE_LAUNCH").put("metaTag", url))).toString());
                b.append("\n→ mit Adresse starten: ").append(horche(l, 1500, ""));
                if (h.angekommen(12_000)) return "";
            }
            // 2. Seite als eigene Anwendung starten
            b.append("\n→ als Web-App: ").append(webApp(url));
            if (h.angekommen(6000)) return "";
            // 3. Neuere Geräte öffnen nur die Startseite. Dort bedient die App Mauszeiger und Tastatur wie eine Fernbedienung.
            h.sagt("Jukester tippt die Adresse jetzt selbst ein. Das dauert bis zu einer Minute, bitte die Fernbedienung so lange liegen lassen.");
            if (da.isEmpty()) da = BROWSER[0];
            b.append("\n→ ").append(da).append(" starten: ").append(starte(da));
            horche(l, 7000, "");
            if (tippe(l, url, h, b)) return "";
        }
        return b.toString();
    }

    /** Sammelt Meldungen, bis die gesuchte kommt oder die Zeit um ist. Gibt die Namen zurück. */
    private static String horche(Leitung l, int ms, String bis) throws IOException {
        StringBuilder b = new StringBuilder();
        long ende = System.currentTimeMillis() + ms;
        try {
            while (System.currentTimeMillis() < ende) {
                JSONObject a = new JSONObject(l.lies((int) Math.max(1, ende - System.currentTimeMillis())));
                String e = a.optString("event");
                b.append(b.length() == 0 ? "" : ", ").append(e.isEmpty() ? kurz(new Exception(a.toString())) : e);
                if ("ms.error".equals(e)) b.append(" ").append(a.opt("data"));
                if (!bis.isEmpty() && bis.equals(e)) break;
            }
        } catch (SocketTimeoutException still) { /* Ruhe ist normal */
        } catch (JSONException e) {
            b.append("unlesbar");
        }
        return b.length() == 0 ? "still" : b.toString();
    }

    private String webApp(String url) {
        try (Leitung l = new Leitung(ip, 8001, 0, "/api/v2/channels/de.partyjukebox.jukester?name=SnVrZXN0ZXI=", 5000)) {
            horche(l, 3000, "ms.channel.connect");
            l.sende(new JSONObject().put("id", "start").put("method", "ms.webapplication.start").put("params", new JSONObject().put("url", url)).toString());
            return horche(l, 3000, "");
        } catch (IOException | JSONException e) {
            return kurz(e);
        }
    }

    private static final String IME = "ms.remote.imeStart";
    // Mitte der Adresszeile, von der linken oberen Ecke aus. Mehrere Versuche, weil die Zeigerschritte je nach Gerät verschieden groß sind.
    private static final int[][] ZEILE = {{700, 105}, {700, 75}, {700, 140}, {400, 55}, {900, 180}, {1000, 90}};

    private static boolean tippe(Leitung l, String url, Helfer h, StringBuilder b) throws IOException, JSONException {
        for (int[] z : ZEILE) {
            for (int i = 0; i < 12; i++) maus(l, -200, -120);
            horche(l, 300, "");
            for (int i = 0; i < 10; i++) maus(l, z[0] / 10, z[1] / 10);
            horche(l, 400, "");
            taste(l, "KEY_ENTER");
            String m = horche(l, 3000, IME);
            b.append("\n→ Klick ").append(z[0]).append("/").append(z[1]).append(": ").append(m);
            if (!m.contains(IME)) continue;
            l.sende(new JSONObject().put("method", "ms.channel.emit").put("params", new JSONObject().put("event", "custom.remote.textReceived").put("to", "broadcast")).toString());
            l.sende(fern(new JSONObject().put("Cmd", Leitung.base64(url.getBytes(StandardCharsets.UTF_8))).put("DataOfCmd", "base64").put("TypeOfRemote", "SendInputString")));
            b.append("\n→ Text: ").append(horche(l, 1500, ""));
            l.sende(fern(new JSONObject().put("TypeOfRemote", "SendInputEnd")));
            b.append("\n→ Fertig: ").append(horche(l, 1500, ""));
            if (h.angekommen(6000)) return true;
            taste(l, "KEY_ENTER");
            b.append("\n→ OK: ").append(horche(l, 1000, ""));
            return h.angekommen(12_000);
        }
        return false;
    }

    private static String fern(JSONObject p) throws JSONException {
        return new JSONObject().put("method", "ms.remote.control").put("params", p).toString();
    }

    private static void taste(Leitung l, String t) throws IOException, JSONException {
        l.sende(fern(new JSONObject().put("Cmd", "Click").put("DataOfCmd", t).put("Option", "false").put("TypeOfRemote", "SendRemoteKey")));
    }

    private static void maus(Leitung l, int x, int y) throws IOException, JSONException {
        l.sende(fern(new JSONObject().put("Cmd", "Move").put("Position", new JSONObject().put("x", x).put("y", y).put("Time", "0")).put("TypeOfRemote", "ProcessMouseDevice")));
        try {
            Thread.sleep(40);
        } catch (InterruptedException e) {
            throw new IOException(e);
        }
    }

    private String zustand(String nummer) {
        try {
            JSONObject a = new JSONObject(hole("http://" + ip + ":8001/api/v2/applications/" + nummer));
            return a.optBoolean("visible") ? "sichtbar" : a.optBoolean("running") ? "läuft im Hintergrund" : "vorhanden";
        } catch (IOException | JSONException e) {
            return "fehlt";
        }
    }

    private String starte(String nummer) {
        try {
            HttpURLConnection c = (HttpURLConnection) new URL("http://" + ip + ":8001/api/v2/applications/" + nummer).openConnection();
            c.setConnectTimeout(2000);
            c.setReadTimeout(5000);
            c.setRequestMethod("POST");
            c.setDoOutput(true);
            c.setFixedLengthStreamingMode(0);
            c.getOutputStream().close();
            int code = c.getResponseCode();
            c.disconnect();
            return code < 300 ? "angenommen" : "Fehler " + code;
        } catch (IOException e) {
            return kurz(e);
        }
    }

    // ------------------------------------------------------------------ Netz

    private static String hole(String url) throws IOException {
        HttpURLConnection c = (HttpURLConnection) new URL(url).openConnection();
        c.setConnectTimeout(2000);
        c.setReadTimeout(3000);
        try (InputStream in = c.getInputStream()) {
            ByteArrayOutputStream o = new ByteArrayOutputStream();
            byte[] b = new byte[4096];
            for (int n; (n = in.read(b)) > 0 && o.size() < 200_000; ) o.write(b, 0, n);
            return o.toString("UTF-8");
        } finally {
            c.disconnect();
        }
    }

    /** Kleine WebSocket-Verbindung, nur Text. Fernseher haben selbst ausgestellte Zertifikate, die niemand prüfen kann. */
    static final class Leitung implements Closeable {
        private final Socket socket;
        private final DataInputStream in;
        private final OutputStream out;
        private final SecureRandom zufall = new SecureRandom();
        final String art;

        /**
         * Neuere LG nehmen nur verschlüsselte Verbindungen an, verschlucken sich aber an der langen Begrüßung neuer Android-Versionen
         * und antworten dann gar nicht. Deshalb zuerst TLS 1.2, dann wie üblich, dann älterer Schlüsseltausch, zuletzt unverschlüsselt.
         */
        static Leitung lg(String host, int warte) throws IOException {
            StringBuilder b = new StringBuilder();
            for (int art : new int[]{1, 2, 3, 0}) {
                try {
                    return new Leitung(host, art == 0 ? 3000 : 3001, art, "/", warte);
                } catch (IOException e) {
                    if (String.valueOf(e.getMessage()).contains("CERTIFICATE_REQUIRED")) throw new Klartext("gehört nicht zu einem LG");
                    b.append(b.length() == 0 ? "" : "; ").append(ARTEN[art]).append(": ").append(kurz(e));
                }
            }
            throw new Klartext(b.toString());
        }

        private static final String[] ARTEN = {"offen", "TLS 1.2", "TLS", "TLS alt"};

        /** tls: Stelle in ARTEN */
        Leitung(String host, int port, int tls, String pfad, int warte) throws IOException {
            art = ARTEN[tls];
            Socket s = new Socket();
            try {
                s.connect(new InetSocketAddress(host, port), warte);
                s.setSoTimeout(warte);
                if (tls > 0) s = verschluesselt(s, host, port, tls);
                socket = s;
                in = new DataInputStream(new BufferedInputStream(s.getInputStream()));
                out = s.getOutputStream();
                byte[] k = new byte[16];
                zufall.nextBytes(k);
                out.write(("GET " + pfad + " HTTP/1.1\r\nHost: " + host + ":" + port + "\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: "
                        + base64(k) + "\r\nSec-WebSocket-Version: 13\r\n\r\n").getBytes(StandardCharsets.US_ASCII));
                out.flush();
                if (!zeile().contains(" 101")) throw new IOException("Kein WebSocket");
                while (!zeile().isEmpty()) { /* Kopfzeilen überspringen */ }
            } catch (IOException | RuntimeException e) {
                s.close();
                throw e;
            }
        }

        private String zeile() throws IOException {
            StringBuilder b = new StringBuilder();
            for (int c; (c = in.readUnsignedByte()) != '\n'; ) {
                if (c != '\r') b.append((char) c);
                if (b.length() > 8000) throw new IOException("Zeile zu lang");
            }
            return b.toString();
        }

        void sende(String text) throws IOException {
            rahmen(1, text.getBytes(StandardCharsets.UTF_8));
        }

        private synchronized void rahmen(int art, byte[] d) throws IOException {
            ByteArrayOutputStream o = new ByteArrayOutputStream();
            o.write(0x80 | art);
            if (d.length < 126) {
                o.write(0x80 | d.length);
            } else {
                o.write(0x80 | 126);
                o.write(d.length >> 8);
                o.write(d.length);
            }
            byte[] m = new byte[4];
            zufall.nextBytes(m);
            o.write(m, 0, 4);
            for (int i = 0; i < d.length; i++) o.write(d[i] ^ m[i & 3]);
            out.write(o.toByteArray());
            out.flush();
        }

        /** Nächste Nachricht, höchstens warte Millisekunden */
        String lies(int warte) throws IOException {
            long bis = System.currentTimeMillis() + warte;
            ByteArrayOutputStream o = new ByteArrayOutputStream();
            while (true) {
                long rest = bis - System.currentTimeMillis();
                if (rest <= 0) throw new SocketTimeoutException();
                socket.setSoTimeout((int) rest);
                int a = in.readUnsignedByte(), b = in.readUnsignedByte();
                long n = b & 127;
                if (n == 126) n = in.readUnsignedShort();
                else if (n == 127) n = in.readLong();
                if (n < 0 || n + o.size() > 1_000_000) throw new IOException("Nachricht zu groß");
                byte[] m = new byte[4], d = new byte[(int) n];
                boolean maske = (b & 128) != 0;
                if (maske) in.readFully(m);
                in.readFully(d);
                if (maske) for (int i = 0; i < d.length; i++) d[i] ^= m[i & 3];
                int art = a & 15;
                if (art == 8) throw new Klartext("Der Fernseher hat die Verbindung beendet.");
                if (art == 9) rahmen(10, d);
                if (art >= 8) continue;
                o.write(d, 0, d.length);
                if ((a & 128) != 0) return o.toString("UTF-8");
            }
        }

        @Override
        public void close() throws IOException {
            socket.close();
        }

        private static Socket verschluesselt(Socket s, String host, int port, int tls) throws IOException {
            try {
                SSLContext c = SSLContext.getInstance("TLS");
                c.init(null, new TrustManager[]{new X509TrustManager() {
                    @Override public void checkClientTrusted(X509Certificate[] k, String art) { }
                    @Override public void checkServerTrusted(X509Certificate[] k, String art) { }
                    @Override public X509Certificate[] getAcceptedIssuers() { return new X509Certificate[0]; }
                }}, null);
                SSLSocket t = (SSLSocket) c.getSocketFactory().createSocket(s, host, port, true);
                if (tls != 2) t.setEnabledProtocols(new String[]{"TLSv1.2"});
                if (tls == 3) {
                    List<String> l = new ArrayList<>();
                    for (String x : t.getSupportedCipherSuites()) if (x.startsWith("TLS_RSA_WITH_AES")) l.add(x);
                    if (!l.isEmpty()) t.setEnabledCipherSuites(l.toArray(new String[0]));
                }
                t.startHandshake();
                return t;
            } catch (java.security.GeneralSecurityException e) {
                throw new IOException(e);
            }
        }

        // Android kennt java.util.Base64 erst ab Version 8
        static String base64(byte[] b) {
            String z = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
            StringBuilder o = new StringBuilder();
            for (int i = 0; i < b.length; i += 3) {
                int n = (b[i] & 255) << 16 | (i + 1 < b.length ? (b[i + 1] & 255) << 8 : 0) | (i + 2 < b.length ? b[i + 2] & 255 : 0);
                o.append(z.charAt(n >> 18)).append(z.charAt(n >> 12 & 63)).append(i + 1 < b.length ? z.charAt(n >> 6 & 63) : '=').append(i + 2 < b.length ? z.charAt(n & 63) : '=');
            }
            return o.toString();
        }
    }
}
