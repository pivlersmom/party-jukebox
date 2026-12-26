package de.partyjukebox.tv;

import android.content.ContentProvider;
import android.content.ContentValues;
import android.database.Cursor;
import android.database.MatrixCursor;
import android.net.Uri;

/** Gibt der Jukester-App die hier eingerichtete Adresse des Add-ons (nur Apps mit derselben Signatur). */
public class AddressProvider extends ContentProvider {

    static final Uri ADDRESS = Uri.parse("content://de.partyjukebox.tv.address/address");

    @Override
    public boolean onCreate() {
        return true;
    }

    @Override
    public Cursor query(Uri uri, String[] projection, String selection, String[] args, String order) {
        MatrixCursor c = new MatrixCursor(new String[]{"address"});
        if (getContext() != null) c.addRow(new Object[]{ServerAddress.get(getContext())});
        return c;
    }

    @Override
    public String getType(Uri uri) {
        return null;
    }

    @Override
    public Uri insert(Uri uri, ContentValues values) {
        return null;
    }

    @Override
    public int delete(Uri uri, String selection, String[] args) {
        return 0;
    }

    @Override
    public int update(Uri uri, ContentValues values, String selection, String[] args) {
        return 0;
    }
}
