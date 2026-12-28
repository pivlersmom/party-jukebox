package de.partyjukebox.jukebox;

import android.annotation.SuppressLint;
import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.content.pm.ApplicationInfo;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.view.KeyEvent;
import android.view.View;
import android.view.ViewGroup;
import android.webkit.JavascriptInterface;
import android.webkit.RenderProcessGoneDetail;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.FrameLayout;
import android.widget.TextView;

import java.util.Locale;

/**
 * Jukebox-App: zeigt <adresse>/jukebox.html.
 * Einstellungen: App-Symbol lange drücken → "Einstellungen", Zurück lange drücken,
 * Menü-Taste oder Schaltfläche im Verbindungsfehler-Hinweis.
 */
public class MainActivity extends Activity {

    static final String ACTION_SETTINGS = "de.partyjukebox.jukebox.EINSTELLUNGEN";
    private static final int REQ_SETUP = 1;
    private static final int REQ_FOTO = 2;
    private static final long RETRY_MS = 10_000;
    private static final long LONG_PRESS_BACK_MS = 800;

    private final Handler handler = new Handler(Looper.getMainLooper());
    private FrameLayout root;
    private WebView web;
    private View offline;
    private TextView offlineDetail;
    private String target = "";
    private boolean loadError; // wird nur vor eigenen Ladeversuchen zurückgesetzt
    private boolean setupOpen;
    private boolean quiz; // Jukester (Musikquiz) statt Jukebox, siehe build.gradle
    private Sender sender; // nur Jukester: Google Cast direkt aus der App
    private long backDownAt;
    private boolean backLongFired;

    private final Runnable retry = this::load;   // lädt auch nach einem WLAN-Wechsel die passende Adresse

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_main);
        root = findViewById(R.id.root);
        offline = findViewById(R.id.offline);
        offlineDetail = findViewById(R.id.offline_detail);
        findViewById(R.id.btn_retry).setOnClickListener(v -> load());
        findViewById(R.id.btn_settings).setOnClickListener(v -> openSetup());

        if ((getApplicationInfo().flags & ApplicationInfo.FLAG_DEBUGGABLE) != 0) {
            WebView.setWebContentsDebuggingEnabled(true); // nur in Debug-Builds
        }
        quiz = getResources().getBoolean(R.bool.quiz);
        if (quiz) {
            // Als Spielbrett darf das Tablet quer liegen, und der Bildschirm bleibt beim Spielen an
            setRequestedOrientation(android.content.pm.ActivityInfo.SCREEN_ORIENTATION_FULL_USER);
            getWindow().addFlags(android.view.WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        }
        if (quiz) sender = new Sender(this, this::castStand);
        createWebView();

        if (quiz && !ServerAddress.ready(this, quiz) && !isSettingsIntent(getIntent())) {
            search();
        } else if (!ServerAddress.ready(this, quiz) || isSettingsIntent(getIntent())) {
            openSetup();
        } else {
            load();
        }
        if (savedInstanceState == null && !quiz) { showSplash(); handler.postDelayed(this::playStartSound, 400); }
    }

    /** Beim Start kurz: bewegtes Logo + "created by pivlersmom" (blendet nach 3,5 s aus, die Jukebox lädt dahinter) */
    private void showSplash() {
        final FrameLayout sp = new FrameLayout(this);
        sp.setBackgroundColor(0xFF0B0D14);
        sp.setClickable(true);
        View logo = new LogoView(this);   // bewegtes Logo: Balken hüpfen, Farben wandern im Bogen
        int size = (int) (Math.min(getResources().getDisplayMetrics().widthPixels, getResources().getDisplayMetrics().heightPixels) * 0.45f);
        sp.addView(logo, new FrameLayout.LayoutParams(size, size, android.view.Gravity.CENTER));
        TextView by = new TextView(this);
        by.setText("created by pivlersmom");
        by.setGravity(android.view.Gravity.CENTER_HORIZONTAL);   // Text mittig (die Zeile ist so breit wie der Bildschirm)
        by.setTextColor(0x99F2F5FB);
        by.setTextSize(13);
        by.setLetterSpacing(0.12f);
        // ganz unten am Bildschirmrand
        FrameLayout.LayoutParams bl = new FrameLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT,
                android.view.Gravity.BOTTOM | android.view.Gravity.CENTER_HORIZONTAL);
        bl.bottomMargin = (int) (48 * getResources().getDisplayMetrics().density);
        sp.addView(by, bl);
        root.addView(sp, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
        logo.setScaleX(0.85f); logo.setScaleY(0.85f); logo.setAlpha(0f);
        logo.animate().scaleX(1f).scaleY(1f).alpha(1f).setDuration(700).start();
        by.setAlpha(0f);
        by.animate().alpha(1f).setStartDelay(500).setDuration(800).start();
        handler.postDelayed(() -> sp.animate().alpha(0f).setDuration(500)
                .withEndAction(() -> root.removeView(sp)).start(), 3500);
    }

    /*
     * Lernkarte: Start-Sound
     * Beim Start einmal Bass-Wumms + jubelndes Publikum (Medien-Lautstärke, etwas leiser).
     * Still bleibt es, wenn schon Musik läuft.
     */
    private void playStartSound() {
        android.media.AudioManager am = (android.media.AudioManager) getSystemService(AUDIO_SERVICE);
        if (am == null || am.isMusicActive()) return;   // lautlos/vibrieren betrifft nur Klingeltöne – Medien-Lautstärke gilt
        try {
            final android.media.MediaPlayer mp = new android.media.MediaPlayer();
            mp.setAudioAttributes(new android.media.AudioAttributes.Builder()
                    .setUsage(android.media.AudioAttributes.USAGE_MEDIA)
                    .setContentType(android.media.AudioAttributes.CONTENT_TYPE_SONIFICATION).build());
            android.content.res.AssetFileDescriptor fd = getResources().openRawResourceFd(R.raw.start_sound);
            mp.setDataSource(fd.getFileDescriptor(), fd.getStartOffset(), fd.getLength());
            fd.close();
            mp.setVolume(0.7f, 0.7f);
            mp.setOnPreparedListener(m -> m.start());
            mp.setOnCompletionListener(m -> m.release());
            mp.setOnErrorListener((m, w, x) -> { m.release(); return true; });
            mp.prepareAsync();
        } catch (Exception ignored) { }
    }

    @Override
    protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        setIntent(intent);
        if (isSettingsIntent(intent)) openSetup();
        else if (isOpenIntent(intent) && ServerAddress.ready(this, quiz) && web != null) {
            // partyjukebox://open (Jukebox-Logo auf der Gäste-Seite): zurück zur Jukebox
            String u = web.getUrl();
            if (u == null || !quiz && !u.contains("/jukebox.html")) load();
        }
    }

    private static boolean isOpenIntent(Intent i) {
        return i != null && Intent.ACTION_VIEW.equals(i.getAction()) && i.getData() != null
                && "partyjukebox".equals(i.getData().getScheme());
    }

    private static boolean isSettingsIntent(Intent i) {
        return i != null && ACTION_SETTINGS.equals(i.getAction());
    }

    @SuppressLint({"SetJavaScriptEnabled", "AddJavascriptInterface"})
    private void createWebView() {
        web = new WebView(this);
        web.setBackgroundColor(0xFF0B0D14);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setDatabaseEnabled(true);
        s.setMediaPlaybackRequiresUserGesture(false);
        s.setCacheMode(WebSettings.LOAD_DEFAULT);
        web.setWebChromeClient(new WebChromeClient() {
            @Override
            public boolean onShowFileChooser(WebView view, ValueCallback<Uri[]> callback, FileChooserParams params) {
                return quiz && fotoWaehlen(callback);
            }
        });
        web.setWebViewClient(new JukeboxClient());
        // Optional für die Seite: window.PartyJukeboxApp.openSettings() öffnet die Einrichtung
        web.addJavascriptInterface(sender != null && sender.da() ? new CastBridge() : new Bridge(), "PartyJukeboxApp");
        root.addView(web, 0, new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
    }

    // ---------- Jukester: Teambild ----------
    private ValueCallback<Uri[]> fotoZiel;

    private java.io.File fotoDatei() {
        return new java.io.File(getCacheDir(), "foto.jpg");
    }

    /** Auswahl zwischen Galerie und Kamera. Die Kamera schreibt in eine eigene Datei, in der Galerie landet nichts. */
    private boolean fotoWaehlen(ValueCallback<Uri[]> callback) {
        if (fotoZiel != null) fotoZiel.onReceiveValue(null);
        fotoZiel = callback;
        Uri ziel = Uri.parse("content://" + getPackageName() + ".foto/foto.jpg");
        int rechte = Intent.FLAG_GRANT_WRITE_URI_PERMISSION | Intent.FLAG_GRANT_READ_URI_PERMISSION;
        //noinspection ResultOfMethodCallIgnored
        fotoDatei().delete();
        Intent kamera = new Intent(android.provider.MediaStore.ACTION_IMAGE_CAPTURE)
                .putExtra(android.provider.MediaStore.EXTRA_OUTPUT, ziel).addFlags(rechte);
        kamera.setClipData(android.content.ClipData.newRawUri("", ziel));
        Intent galerie = new Intent(Intent.ACTION_GET_CONTENT).addCategory(Intent.CATEGORY_OPENABLE).setType("image/*");
        Intent wahl = Intent.createChooser(galerie, "Teambild").putExtra(Intent.EXTRA_INITIAL_INTENTS, new Intent[]{kamera});
        try {
            startActivityForResult(wahl, REQ_FOTO);
            return true;
        } catch (ActivityNotFoundException e) {
            fotoZiel = null;
            return false;
        }
    }

    private void fotoFertig(int resultCode, Intent data) {
        ValueCallback<Uri[]> ziel = fotoZiel;
        fotoZiel = null;
        if (ziel == null) return;
        Uri bild = resultCode == RESULT_OK && data != null ? data.getData() : null;
        if (bild == null && resultCode == RESULT_OK && fotoDatei().length() > 0) {
            bild = Uri.parse("content://" + getPackageName() + ".foto/foto.jpg");
        }
        ziel.onReceiveValue(bild == null ? null : new Uri[]{bild});
    }

    /** Schnittstelle für jukebox.html (nur Einstellungen öffnen, sonst nichts). */
    public class Bridge {
        @JavascriptInterface
        public void openSettings() {
            runOnUiThread(MainActivity.this::openSetup);
        }

        /** Jukester: „Zur Jukebox“ öffnet die installierte Jukebox-App, ohne App die Web-Jukebox im Browser. */
        @JavascriptInterface
        public void openJukebox() {
            runOnUiThread(() -> {
                try {
                    startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse("partyjukebox://open")).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
                } catch (ActivityNotFoundException missing) {
                    try {
                        startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(ServerAddress.get(MainActivity.this) + "/jukebox.html")));
                    } catch (ActivityNotFoundException ignored) { }
                }
            });
        }

        /** Jukester: Die Seite meldet die eingetragene Internetadresse, damit die App auch unterwegs geht. */
        @JavascriptInterface
        public void setRemote(String url) {
            if (quiz && url != null && url.matches("https://[\\w.-]+(:\\d+)?(/[\\w./-]*)?")) {
                ServerAddress.prefs(MainActivity.this).edit().putString(ServerAddress.KEY_REMOTE, ServerAddress.quizBase(url)).apply();
            }
        }

        /** Jukester: App auf einen Fernseher in diesem WLAN bringen. url ist der Link, den der Fernseher öffnen soll. */
        @JavascriptInterface
        public void tvApp(String url) {
            if (!quiz || url == null || !TvActivity.LINK.matcher(url).matches()) return;
            runOnUiThread(() -> startActivity(new Intent(MainActivity.this, TvActivity.class).putExtra("url", url)));
        }

        /** Jukester: laufendes Spiel in Chrome weiterführen, denn nur ein Browser kann an Chromecast senden. */
        @JavascriptInterface
        public void browser(String url) {
            if (!quiz || url == null || !url.startsWith("https://")) return;
            runOnUiThread(() -> {
                Intent i = new Intent(Intent.ACTION_VIEW, Uri.parse(url)).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                try {
                    startActivity(new Intent(i).setPackage("com.android.chrome"));
                } catch (ActivityNotFoundException noChrome) {
                    try {
                        startActivity(i);
                    } catch (ActivityNotFoundException none) {
                        android.widget.Toast.makeText(MainActivity.this, "Auf diesem Handy ist kein Browser installiert.", android.widget.Toast.LENGTH_LONG).show();
                    }
                }
            });
        }

        /** Jukester: Die Seite zeigt den Foto-Knopf nur, wenn die App Fotos übergeben kann. */
        @JavascriptInterface
        public boolean fotos() {
            return quiz;
        }

        /** Text über das Teilen-Menü von Android weitergeben (z. B. die Einladung zum Mitsteuern) */
        @JavascriptInterface
        public void share(String text) {
            runOnUiThread(() -> {
                try {
                    Intent i = new Intent(Intent.ACTION_SEND).setType("text/plain").putExtra(Intent.EXTRA_TEXT, text == null ? "" : text);
                    startActivity(Intent.createChooser(i, "Teilen"));
                } catch (Exception ignored) { }
            });
        }
    }

    /** Nur wenn das Handy Google Cast kann. Die Spielseite erkennt an „cast“, dass die App selbst sendet. */
    public final class CastBridge extends Bridge {
        /** Raum, Schlüssel und Internetadresse vorab, damit der Fernseher nach dem Verbinden gleich loslegt */
        @JavascriptInterface
        public void castRaum(String kennung, String raum, String schluessel, String basis) {
            runOnUiThread(() -> sender.raum(kennung, raum, schluessel, basis));
        }

        /** Geräteliste öffnen */
        @JavascriptInterface
        public void cast() {
            runOnUiThread(() -> {
                if (isFinishing()) return;
                try {
                    sender.waehlen();
                } catch (RuntimeException e) {
                    android.widget.Toast.makeText(MainActivity.this, "Die Geräteliste ließ sich nicht öffnen.", android.widget.Toast.LENGTH_LONG).show();
                }
            });
        }
    }

    /** Der Spielseite sagen, ob ein Fernseher verbunden ist */
    /** Fragt die Spielseite, wie viele Fernseher gerade verbunden sind */
    void fernseherZahl(android.webkit.ValueCallback<String> antwort) {
        if (web != null) web.evaluateJavascript("typeof S!=='undefined'&&S&&S.tvs||0", antwort);
    }

    private void castStand(boolean an, String name) {
        if (web != null) web.evaluateJavascript("window.castVomHandy&&castVomHandy(" + an + "," + org.json.JSONObject.quote(name) + ")", null);
    }

    /** Kurzer Hinweis, solange noch keine Seite da ist */
    private void note(String text) {
        web.loadDataWithBaseURL(null, "<body style='margin:0;height:100vh;display:grid;place-items:center;background:#05070c;color:#fff;font:20px sans-serif'>" + text + "</body>", "text/html", "UTF-8", null);
    }

    /** Erster Start von Jukester: Add-on im WLAN suchen, erst wenn das nicht klappt nach der Adresse fragen. */
    private void search() {
        note("Jukester wird im WLAN gesucht …");
        new Thread(() -> {
            final String found = ServerAddress.find();
            runOnUiThread(() -> {
                if (isFinishing() || web == null) return;
                if (found.isEmpty()) {
                    openSetup();
                    return;
                }
                ServerAddress.prefs(this).edit().putString(ServerAddress.KEY_ADDRESS, found).apply();
                web.clearHistory();
                load();
            });
        }).start();
    }

    private void load() {
        if (!quiz) {
            target = ServerAddress.page(this, false);
            reload();
            return;
        }
        // Jukester schaut erst nach, ob es zu Hause ist oder unterwegs
        if (target.isEmpty()) note("Jukester wird gesucht …");
        new Thread(() -> {
            final String page = ServerAddress.page(this, true);
            // Ohne Internetadresse und nicht zu Hause: sofort sagen, was fehlt, statt lange dunkel zu bleiben
            final boolean lost = ServerAddress.remote(this).isEmpty() && !ServerAddress.pingQuiz(page.substring(0, page.length() - 1), 2500);
            runOnUiThread(() -> {
                if (isFinishing() || web == null) return;
                target = page;
                if (lost) {
                    onLoadFailed(getString(R.string.offline_away));
                    return;
                }
                reload();
            });
        }, "pj-page").start();
    }

    private void reload() {
        handler.removeCallbacks(retry);
        if (web == null || target.isEmpty()) return;
        loadError = false;
        web.loadUrl(target);
    }

    private void openSetup() {
        if (setupOpen) return;
        setupOpen = true;
        startActivityForResult(new Intent(this, SetupActivity.class), REQ_SETUP);
    }

    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        super.onActivityResult(requestCode, resultCode, data);
        if (requestCode == REQ_FOTO) {
            fotoFertig(resultCode, data);
            return;
        }
        if (requestCode != REQ_SETUP) return;
        setupOpen = false;
        if (!ServerAddress.ready(this, quiz)) {
            finish(); // Einrichtung ohne Speichern verlassen → App beenden
        } else if (resultCode == RESULT_OK || target.isEmpty()) {
            web.clearHistory();
            load();
        }
    }

    /** Seite nicht erreichbar: Hinweis mit Schaltflächen zeigen, alle 10 s neu versuchen. */
    private void onLoadFailed(String reason) {
        loadError = true;
        offlineDetail.setText(target + (reason != null && !reason.isEmpty() ? "\n(" + reason + ")" : ""));
        offline.setVisibility(View.VISIBLE);
        handler.removeCallbacks(retry);
        handler.postDelayed(retry, RETRY_MS);
    }

    private class JukeboxClient extends WebViewClient {
        @Override
        public void onPageFinished(WebView view, String url) {
            if (!loadError) {
                offline.setVisibility(View.GONE);
                handler.removeCallbacks(retry);
            }
        }

        @Override
        public void onReceivedError(WebView view, WebResourceRequest request, WebResourceError error) {
            if (Build.VERSION.SDK_INT >= 23 && request.isForMainFrame()) {
                onLoadFailed(String.valueOf(error.getDescription()));
            }
        }

        @SuppressWarnings("deprecation")
        @Override
        public void onReceivedError(WebView view, int errorCode, String description, String failingUrl) {
            if (Build.VERSION.SDK_INT < 23) onLoadFailed(description);
        }

        @Override
        public void onReceivedHttpError(WebView view, WebResourceRequest request, WebResourceResponse response) {
            if (Build.VERSION.SDK_INT >= 23 && request.isForMainFrame() && response.getStatusCode() >= 400) {
                onLoadFailed("HTTP " + response.getStatusCode());
            }
        }

        @SuppressWarnings("deprecation")
        @Override
        public boolean shouldOverrideUrlLoading(WebView view, String url) {
            return openExternalIfForeign(url);
        }

        @Override
        public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
            if (!request.isForMainFrame()) return false;
            return openExternalIfForeign(request.getUrl().toString());
        }

        @Override
        public boolean onRenderProcessGone(WebView view, RenderProcessGoneDetail detail) {
            // WebView-Prozess beendet: neue WebView statt App-Absturz
            if (view == web) {
                root.removeView(web);
                web.destroy();
                createWebView();
                handler.removeCallbacks(retry);
                handler.postDelayed(retry, 500);
            }
            return true;
        }
    }

    /** Links zu anderen Servern (z. B. Künstlerseiten) im Browser öffnen, eigene Seiten in der App. */
    private boolean openExternalIfForeign(String url) {
        if (url == null) return false;
        Uri u = Uri.parse(url);
        Uri base = Uri.parse(quiz ? target : ServerAddress.get(this));
        String scheme = u.getScheme() != null ? u.getScheme().toLowerCase(Locale.ROOT) : "";
        if (scheme.isEmpty() || scheme.equals("about") || scheme.equals("data") || scheme.equals("blob")
                || scheme.equals("javascript") || scheme.equals("file")) {
            return false; // interne Seiten der WebView
        }
        boolean sameServer = (scheme.equals("http") || scheme.equals("https"))
                && u.getHost() != null && u.getHost().equalsIgnoreCase(base.getHost())
                && u.getPort() == base.getPort();
        if (sameServer) return false;
        try {
            startActivity(new Intent(Intent.ACTION_VIEW, u));
        } catch (ActivityNotFoundException ignored) {
            // keine passende App – Link ignorieren
        }
        return true;
    }

    // ------------------------------------------------------------------ Tasten

    @Override
    public boolean dispatchKeyEvent(KeyEvent e) {
        int code = e.getKeyCode();
        int action = e.getAction();

        if (code == KeyEvent.KEYCODE_MENU) {
            if (action == KeyEvent.ACTION_UP) openSetup();
            return true;
        }

        if (code == KeyEvent.KEYCODE_BACK) {
            if (action == KeyEvent.ACTION_DOWN) {
                if (e.getRepeatCount() == 0) {
                    backDownAt = e.getEventTime();
                    backLongFired = false;
                } else if (!backLongFired && e.getEventTime() - backDownAt >= LONG_PRESS_BACK_MS) {
                    backLongFired = true;
                    openSetup(); // Zurück lange gedrückt → Einstellungen
                }
            } else if (action == KeyEvent.ACTION_UP && !backLongFired && !e.isCanceled()) {
                if (web != null && web.canGoBack() && offline.getVisibility() != View.VISIBLE) {
                    web.goBack();
                } else {
                    finish();
                }
            }
            return true;
        }
        return super.dispatchKeyEvent(e);
    }

    // ------------------------------------------------------------------ Lebenszyklus

    @Override
    protected void onResume() {
        super.onResume();
        // Update vom Add-on? (nach dem Startbild, höchstens alle 6 h)
        handler.postDelayed(() -> Updater.check(this, ServerAddress.get(this), quiz ? "jukester_handy" : "jukebox", quiz ? "Jukester-Handy.apk" : "PartyJukebox-Jukebox.apk", false), 5000);
        if (web != null) web.onResume();
    }

    @Override
    protected void onPause() {
        if (web != null) web.onPause();
        super.onPause();
    }

    @Override
    protected void onDestroy() {
        handler.removeCallbacksAndMessages(null);
        if (sender != null) sender.ende();
        if (web != null) {
            root.removeView(web);
            web.destroy();
            web = null;
        }
        super.onDestroy();
    }
}
