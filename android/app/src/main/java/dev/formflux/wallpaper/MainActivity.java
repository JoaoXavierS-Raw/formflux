package dev.formflux.wallpaper;

import android.app.Activity;
import android.app.WallpaperManager;
import android.content.ActivityNotFoundException;
import android.content.ComponentName;
import android.content.Intent;
import android.graphics.Color;
import android.graphics.drawable.GradientDrawable;
import android.os.Bundle;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.Button;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.Toast;

/** Full-screen preview, three colours, one button. */
public class MainActivity extends Activity {
    private ImageView preview;
    private Button apply;
    private final Button[] chips = new Button[Theme.values().length];

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        FrameLayout root = new FrameLayout(this);
        preview = new ImageView(this);
        preview.setScaleType(ImageView.ScaleType.CENTER_CROP);
        root.addView(preview, new FrameLayout.LayoutParams(-1, -1));

        LinearLayout row = new LinearLayout(this);
        for (Theme theme : Theme.values()) {
            Button chip = button(theme.label);
            chip.setOnClickListener(v -> choose(theme));
            chips[theme.ordinal()] = chip;
            LinearLayout.LayoutParams size = new LinearLayout.LayoutParams(0, dp(48), 1);
            size.setMargins(dp(4), 0, dp(4), 0);
            row.addView(chip, size);
        }
        apply = button(R.string.apply);
        apply.setOnClickListener(v -> openPicker());
        LinearLayout.LayoutParams wide = new LinearLayout.LayoutParams(-1, dp(56));
        wide.setMargins(dp(4), dp(12), dp(4), 0);

        LinearLayout controls = new LinearLayout(this);
        controls.setOrientation(LinearLayout.VERTICAL);
        controls.addView(row);
        controls.addView(apply, wide);
        controls.setOnApplyWindowInsetsListener((v, insets) -> {
            v.setPadding(dp(16), 0, dp(16), dp(20) + insets.getSystemWindowInsetBottom());
            return insets;
        });
        controls.setPadding(dp(16), 0, dp(16), dp(20));
        root.addView(controls, new FrameLayout.LayoutParams(-1,
                ViewGroup.LayoutParams.WRAP_CONTENT, Gravity.BOTTOM));
        root.setSystemUiVisibility(View.SYSTEM_UI_FLAG_LAYOUT_STABLE
                | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN
                | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION);
        setContentView(root);
        show(Theme.chosen(this));
    }

    private void choose(Theme theme) {
        Theme.prefs(this).edit().putInt(Theme.KEY, theme.ordinal()).apply();
        show(theme);
    }

    private void show(Theme theme) {
        preview.setImageResource(theme.still);
        for (Theme other : Theme.values()) {
            Button chip = chips[other.ordinal()];
            boolean on = other == theme;
            chip.setSelected(on);
            chip.setTextColor(on ? other.accent : 0xFFD0D4E0);
            chip.setBackground(pill(0xE60B0E18, on ? other.accent : 0xFF3A4052));
        }
        apply.setTextColor(Color.BLACK);
        apply.setBackground(pill(theme.accent, theme.accent));
    }

    private void openPicker() {
        ComponentName service = new ComponentName(this, CodeWallpaper.class);
        Intent direct = new Intent(WallpaperManager.ACTION_CHANGE_LIVE_WALLPAPER)
                .putExtra(WallpaperManager.EXTRA_LIVE_WALLPAPER_COMPONENT, service);
        try {
            startActivity(direct);
        } catch (ActivityNotFoundException e) {
            try {
                startActivity(new Intent(WallpaperManager.ACTION_LIVE_WALLPAPER_CHOOSER));
            } catch (ActivityNotFoundException none) {
                Toast.makeText(this, R.string.unavailable, Toast.LENGTH_LONG).show();
            }
        }
    }

    private Button button(int text) {
        Button button = new Button(this);
        button.setText(text);
        button.setAllCaps(false);
        button.setTextSize(15);
        button.setStateListAnimator(null);
        button.setPadding(0, 0, 0, 0);
        return button;
    }

    private GradientDrawable pill(int fill, int line) {
        GradientDrawable shape = new GradientDrawable();
        shape.setColor(fill);
        shape.setStroke(dp(1), line);
        shape.setCornerRadius(dp(28));
        return shape;
    }

    private int dp(int value) {
        return Math.round(value * getResources().getDisplayMetrics().density);
    }
}
