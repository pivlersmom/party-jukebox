package de.partyjukebox.jukebox;

import java.io.ByteArrayOutputStream;
import java.io.DataInputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.math.BigInteger;
import java.net.InetSocketAddress;
import java.net.Socket;
import java.net.SocketTimeoutException;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.charset.StandardCharsets;
import java.security.KeyFactory;
import java.security.KeyPair;
import java.security.KeyPairGenerator;
import java.security.interfaces.RSAPrivateCrtKey;
import java.security.spec.PKCS8EncodedKeySpec;

import javax.crypto.Cipher;

/*
 * Lernkarte: ADB vom Handy aus
 * ADB ist das Werkzeug, mit dem Entwickler Apps auf Android-Geräte bringen. Hier steht nur das Nötigste davon:
 *  1. Verbinden (Port 5555). Der Fernseher schickt eine Zufallszahl, die Handy-App unterschreibt sie mit ihrem Schlüssel.
 *  2. Kennt der Fernseher den Schlüssel nicht, fragt er auf dem Bildschirm „Debugging zulassen?“.
 *  3. Danach: Datei hinüberkopieren (sync), installieren und starten (shell).
 * Der Schlüssel entsteht auf dem Handy und bleibt dort. Bewusst ohne Android-Klassen, damit es sich am PC testen lässt.
 */
final class Adb implements AutoCloseable {

    /** Der Fernseher will die neue Kopplung mit Code (Android 11+, „Drahtloses Debugging“). */
    static final class NeedsPairing extends IOException {
        NeedsPairing() { super("Kopplung mit Code nötig"); }
    }

    /** Auf dem Fernseher wurde „Debugging zulassen“ nicht bestätigt. */
    static final class NotAllowed extends IOException {
        NotAllowed() { super("Am Fernseher nicht zugelassen"); }
    }

    interface Progress { void at(long done, long total); }

    private static final int CNXN = 0x4e584e43, AUTH = 0x48545541, OPEN = 0x4e45504f, OKAY = 0x59414b4f, CLSE = 0x45534c43,
            WRTE = 0x45545257, STLS = 0x534c5453;
    private static final int VERSION = 0x01000000, MAX = 64 * 1024;
    /** Kennung für SHA-1 vor der Unterschrift (PKCS#1). Die Zufallszahl zählt selbst schon als fertiger Hash. */
    private static final byte[] SHA1 = {0x30, 0x21, 0x30, 0x09, 0x06, 0x05, 0x2b, 0x0e, 0x03, 0x02, 0x1a, 0x05, 0x00, 0x04, 0x14};

    private final Socket socket = new Socket();
    private DataInputStream in;
    private OutputStream out;
    private int max = 4096, nextId = 1;
    /** Modellname laut Gerät, z. B. „BRAVIA 4K“ */
    String model = "";

    // Ein Paket: Kopf mit 24 Byte, dann die Daten
    private int cmd, arg0, arg1;
    private byte[] data = new byte[0];

    /** @param asked läuft, sobald der Fernseher auf dem Bildschirm nachfragt */
    static Adb connect(String host, int port, RSAPrivateCrtKey key, Runnable asked) throws Exception {
        Adb a = new Adb();
        try {
            a.socket.connect(new InetSocketAddress(host, port), 4000);
            a.socket.setTcpNoDelay(true);
            a.socket.setSoTimeout(10_000);
            a.in = new DataInputStream(new java.io.BufferedInputStream(a.socket.getInputStream(), MAX));
            a.out = a.socket.getOutputStream();
            a.hello(key, asked);
            return a;
        } catch (Exception e) {
            a.close();
            throw e;
        }
    }

    private void hello(RSAPrivateCrtKey key, Runnable asked) throws Exception {
        send(CNXN, VERSION, MAX, "host::\0".getBytes(StandardCharsets.UTF_8));
        boolean signed = false, offered = false;
        while (true) {
            try {
                read();
            } catch (SocketTimeoutException | java.io.EOFException e) {
                if (offered) throw new NotAllowed();
                throw e;
            }
            if (cmd == CNXN) {
                max = Math.max(4096, Math.min(MAX, arg1));
                for (String p : new String(data, StandardCharsets.UTF_8).replace("\0", "").split("[;:]")) {
                    if (p.startsWith("ro.product.model=")) model = p.substring(17).trim();
                }
                socket.setSoTimeout(120_000);
                return;
            }
            if (cmd == STLS) throw new NeedsPairing();
            if (cmd != AUTH || arg0 != 1) continue;
            if (!signed) {
                signed = true;
                byte[] d = new byte[SHA1.length + data.length];
                System.arraycopy(SHA1, 0, d, 0, SHA1.length);
                System.arraycopy(data, 0, d, SHA1.length, data.length);
                Cipher c = Cipher.getInstance("RSA/ECB/PKCS1Padding");
                c.init(Cipher.ENCRYPT_MODE, key);
                send(AUTH, 2, 0, c.doFinal(d));
            } else if (!offered) {
                // Schlüssel unbekannt: anbieten und auf die Antwort am Fernseher warten
                offered = true;
                socket.setSoTimeout(90_000);
                send(AUTH, 3, 0, (publicKey(key) + " jukester@handy\0").getBytes(StandardCharsets.UTF_8));
                if (asked != null) asked.run();
            } else {
                throw new NotAllowed();
            }
        }
    }

    /** Befehl ausführen, Ergebnis ist die Ausgabe. */
    String shell(String command) throws IOException {
        int id = open("shell:" + command);
        ByteArrayOutputStream o = new ByteArrayOutputStream();
        int remote = arg0;
        while (true) {
            read();
            if (arg1 != id) continue;
            if (cmd == WRTE) {
                o.write(data);
                send(OKAY, id, remote, new byte[0]);
            } else if (cmd == CLSE) {
                send(CLSE, id, remote, new byte[0]);
                return new String(o.toByteArray(), StandardCharsets.UTF_8).trim();
            }
        }
    }

    /** Datei auf das Gerät kopieren. */
    void push(File file, String path, Progress progress) throws IOException {
        int id = open("sync:"), remote = arg0;
        byte[] name = (path + ",33188").getBytes(StandardCharsets.UTF_8);
        write(id, remote, sync("SEND", name.length, name, name.length));
        long done = 0, total = file.length();
        byte[] b = new byte[Math.min(max, MAX) - 8];
        try (InputStream f = new FileInputStream(file)) {
            int n;
            while ((n = f.read(b)) > 0) {
                write(id, remote, sync("DATA", n, b, n));
                done += n;
                if (progress != null) progress.at(done, total);
            }
        }
        write(id, remote, sync("DONE", (int) (System.currentTimeMillis() / 1000), new byte[0], 0));
        // Antwort: OKAY oder FAIL mit Text. Sie kann schon beim letzten Schreiben gekommen sein.
        ByteArrayOutputStream a = new ByteArrayOutputStream();
        a.write(early.toByteArray());
        while (a.size() < 8) {
            read();
            if (arg1 != id) continue;
            if (cmd == CLSE) throw new IOException("Übertragung abgebrochen");
            if (cmd == WRTE) {
                a.write(data);
                send(OKAY, id, remote, new byte[0]);
            }
        }
        String s = new String(a.toByteArray(), StandardCharsets.UTF_8);
        early.reset();
        send(CLSE, id, remote, new byte[0]);
        if (!s.startsWith("OKAY")) throw new IOException("Kopieren fehlgeschlagen: " + s.substring(Math.min(8, s.length())));
    }

    // ------------------------------------------------------------------ Kleinteile

    private static byte[] sync(String op, int number, byte[] body, int length) {
        ByteBuffer b = ByteBuffer.allocate(8 + length).order(ByteOrder.LITTLE_ENDIAN);
        b.put(op.getBytes(StandardCharsets.US_ASCII)).putInt(number).put(body, 0, length);
        return b.array();
    }

    private int open(String service) throws IOException {
        int id = nextId++;
        send(OPEN, id, 0, (service + "\0").getBytes(StandardCharsets.UTF_8));
        while (true) {
            read();
            if (arg1 != id) continue;   // Nachzügler eines früheren Kanals
            if (cmd == OKAY) return id;
            if (cmd == CLSE) throw new IOException("Der Fernseher lehnt den Befehl ab");
        }
    }

    private final ByteArrayOutputStream early = new ByteArrayOutputStream();

    /** Schreiben: Erst wenn das Gerät jedes Stück bestätigt hat, kommt das nächste. */
    private void write(int id, int remote, byte[] b) throws IOException {
        for (int p = 0; p < b.length; p += max) {
            send(WRTE, id, remote, java.util.Arrays.copyOfRange(b, p, Math.min(b.length, p + max)));
            while (true) {
                read();
                if (arg1 != id) continue;
                if (cmd == OKAY) break;
                if (cmd == CLSE) throw new IOException("Übertragung abgebrochen (Speicher voll?)");
                if (cmd == WRTE) {
                    early.write(data);
                    send(OKAY, id, remote, new byte[0]);
                }
            }
        }
    }

    private void send(int c, int a0, int a1, byte[] d) throws IOException {
        int sum = 0;
        for (byte x : d) sum += x & 0xff;
        ByteBuffer b = ByteBuffer.allocate(24 + d.length).order(ByteOrder.LITTLE_ENDIAN);
        b.putInt(c).putInt(a0).putInt(a1).putInt(d.length).putInt(sum).putInt(~c).put(d);
        out.write(b.array());
        out.flush();
    }

    private void read() throws IOException {
        byte[] h = new byte[24];
        in.readFully(h);
        ByteBuffer b = ByteBuffer.wrap(h).order(ByteOrder.LITTLE_ENDIAN);
        cmd = b.getInt();
        arg0 = b.getInt();
        arg1 = b.getInt();
        int n = b.getInt();
        b.getInt();
        if (b.getInt() != ~cmd || n < 0 || n > 1 << 20) throw new IOException("Das Gerät spricht kein ADB");
        data = new byte[n];
        in.readFully(data);
    }

    @Override
    public void close() {
        try {
            socket.close();
        } catch (IOException ignored) { }
    }

    // ------------------------------------------------------------------ Schlüssel

    /** Schlüssel der App: beim ersten Mal erzeugen, danach denselben nehmen, sonst fragt der Fernseher jedes Mal. */
    static RSAPrivateCrtKey key(File file) throws Exception {
        if (file.exists()) {
            byte[] b = new byte[(int) file.length()];
            try (DataInputStream i = new DataInputStream(new FileInputStream(file))) {
                i.readFully(b);
                return (RSAPrivateCrtKey) KeyFactory.getInstance("RSA").generatePrivate(new PKCS8EncodedKeySpec(b));
            } catch (Exception broken) {
                // unlesbar: neu erzeugen
            }
        }
        KeyPairGenerator g = KeyPairGenerator.getInstance("RSA");
        g.initialize(2048);
        KeyPair p = g.generateKeyPair();
        try (OutputStream o = new FileOutputStream(file)) {
            o.write(p.getPrivate().getEncoded());
        }
        return (RSAPrivateCrtKey) p.getPrivate();
    }

    /** Öffentlicher Schlüssel im eigenen Format von ADB: Zahlen mit vorbereiteten Hilfswerten, dann Base64. */
    private static String publicKey(RSAPrivateCrtKey k) {
        BigInteger n = k.getModulus(), r32 = BigInteger.ONE.shiftLeft(32);
        ByteBuffer b = ByteBuffer.allocate(524).order(ByteOrder.LITTLE_ENDIAN);
        b.putInt(64);
        b.putInt(r32.subtract(n.modInverse(r32)).intValue());
        little(b, n);
        little(b, BigInteger.ONE.shiftLeft(4096).mod(n));
        b.putInt(k.getPublicExponent().intValue());
        return base64(b.array());
    }

    private static void little(ByteBuffer b, BigInteger v) {
        byte[] x = v.toByteArray();
        for (int i = 0; i < 256; i++) b.put(i < x.length ? x[x.length - 1 - i] : 0);
    }

    /** java.util.Base64 gibt es erst ab Android 8. */
    private static String base64(byte[] d) {
        String z = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
        StringBuilder s = new StringBuilder();
        for (int i = 0; i < d.length; i += 3) {
            int v = (d[i] & 255) << 16 | (i + 1 < d.length ? (d[i + 1] & 255) << 8 : 0) | (i + 2 < d.length ? d[i + 2] & 255 : 0);
            s.append(z.charAt(v >> 18)).append(z.charAt(v >> 12 & 63)).append(i + 1 < d.length ? z.charAt(v >> 6 & 63) : '=').append(i + 2 < d.length ? z.charAt(v & 63) : '=');
        }
        return s.toString();
    }
}
