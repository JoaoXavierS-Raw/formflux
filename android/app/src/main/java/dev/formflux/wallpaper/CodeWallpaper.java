package dev.formflux.wallpaper;

import android.content.SharedPreferences;
import android.content.res.AssetFileDescriptor;
import android.media.MediaPlayer;
import android.service.wallpaper.WallpaperService;
import android.util.Log;
import android.view.SurfaceHolder;

import java.io.IOException;

/** Plays the chosen loop behind the icons, only while it can be seen. */
public class CodeWallpaper extends WallpaperService {
    @Override
    public Engine onCreateEngine() {
        return new Loop();
    }

    private class Loop extends Engine
            implements SharedPreferences.OnSharedPreferenceChangeListener {
        private MediaPlayer player;
        private boolean ready;

        @Override
        public void onCreate(SurfaceHolder holder) {
            super.onCreate(holder);
            Theme.prefs(CodeWallpaper.this).registerOnSharedPreferenceChangeListener(this);
        }

        @Override
        public void onDestroy() {
            Theme.prefs(CodeWallpaper.this).unregisterOnSharedPreferenceChangeListener(this);
            close();
            super.onDestroy();
        }

        @Override
        public void onSurfaceCreated(SurfaceHolder holder) {
            super.onSurfaceCreated(holder);
            open();
        }

        @Override
        public void onSurfaceDestroyed(SurfaceHolder holder) {
            close();
            super.onSurfaceDestroyed(holder);
        }

        @Override
        public void onVisibilityChanged(boolean visible) {
            if (visible && player == null) {
                open();
            } else if (ready) {
                if (visible) player.start();
                else player.pause();
            }
        }

        @Override
        public void onSharedPreferenceChanged(SharedPreferences prefs, String key) {
            if (Theme.KEY.equals(key)) open();
        }

        private void open() {
            close();
            // setSurface, not setDisplay: wallpapers may not keep the screen on
            if (!getSurfaceHolder().getSurface().isValid()) return;
            player = new MediaPlayer();
            int video = Theme.chosen(CodeWallpaper.this).video;
            try (AssetFileDescriptor file = getResources().openRawResourceFd(video)) {
                player.setDataSource(file);
                player.setSurface(getSurfaceHolder().getSurface());
                player.setLooping(true);
                player.setOnPreparedListener(p -> {
                    ready = true;
                    p.setVideoScalingMode(MediaPlayer.VIDEO_SCALING_MODE_SCALE_TO_FIT_WITH_CROPPING);
                    p.start();
                    if (!isVisible()) p.pause();
                });
                player.setOnErrorListener((p, what, extra) -> {
                    Log.e("CodeWallpaper", "playback failed: " + what + ", " + extra);
                    close();          // opened again when next visible
                    return true;
                });
                player.prepareAsync();
            } catch (IOException | IllegalStateException e) {
                Log.e("CodeWallpaper", "cannot open the video", e);
                close();
            }
        }

        private void close() {
            ready = false;
            if (player != null) player.release();
            player = null;
        }
    }
}
