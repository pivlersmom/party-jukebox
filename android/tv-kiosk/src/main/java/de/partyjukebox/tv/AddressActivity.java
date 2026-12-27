package de.partyjukebox.tv;

import android.app.Activity;
import android.content.Intent;
import android.os.Bundle;

/** Nimmt die Adresse von der Handy-App an (per ADB gestartet, siehe Manifest) und öffnet danach die Anzeige. */
public class AddressActivity extends Activity {

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        Intent i = getIntent();
        String address = i.getStringExtra("adresse");
        if (address != null && address.matches("https?://[\\w.:/-]{3,200}")) {
            ServerAddress.prefs(this).edit().putString(ServerAddress.KEY_ADDRESS, address).apply();
        }
        startActivity(new Intent(this, MainActivity.class)
                .putExtra("raum", i.getStringExtra("raum")).putExtra("k", i.getStringExtra("k"))
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TASK));
        finish();
    }
}
