package dev.formflux.wallpaper;

import android.content.Context;
import android.content.SharedPreferences;

/** The colour versions, and which one the user picked. */
enum Theme {
    NEON(R.string.neon, R.raw.neon, R.drawable.neon, 0xFF46D2FF),
    TERMINAL(R.string.terminal, R.raw.terminal, R.drawable.terminal, 0xFF5CFF8A),
    SUNSET(R.string.sunset, R.raw.sunset, R.drawable.sunset, 0xFFFF8A4C);

    static final String KEY = "theme";
    final int label, video, still, accent;

    Theme(int label, int video, int still, int accent) {
        this.label = label;
        this.video = video;
        this.still = still;
        this.accent = accent;
    }

    static SharedPreferences prefs(Context context) {
        return context.getSharedPreferences("wallpaper", Context.MODE_PRIVATE);
    }

    static Theme chosen(Context context) {
        int i = prefs(context).getInt(KEY, 0);
        return values()[i >= 0 && i < values().length ? i : 0];
    }
}
