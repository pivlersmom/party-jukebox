package de.partyjukebox.jukebox;

import android.app.Activity;

/** Die Jukebox-App sendet nicht an Fernseher. Das kann nur Jukester, siehe src/jukester. */
final class Sender {
    interface Stand {
        void verbunden(boolean an, String name);
    }

    Sender(Activity activity, Stand stand) { }

    boolean da() {
        return false;
    }

    void raum(String kennung, String raum, String schluessel, String basis) { }

    void waehlen() { }

    void ende() { }
}
