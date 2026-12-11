package app.swapspace.mangaluru;

import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;

import com.google.androidbrowserhelper.trusted.LauncherActivity;

/**
 * Main Trusted Web Activity launcher for SWAPSPACE.
 * Opens https://swapspace-psi.vercel.app/ inside Chrome without the URL bar once
 * Digital Asset Links match, while keeping Google Sign-In and 30-day login intact.
 */
public class SwapspaceLauncherActivity extends LauncherActivity {

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
    }

    @Override
    protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        if (intent != null && Intent.ACTION_VIEW.equals(intent.getAction()) && intent.getData() != null) {
            Intent relaunch = new Intent(this, SwapspaceLauncherActivity.class);
            relaunch.setAction(Intent.ACTION_VIEW);
            relaunch.setData(intent.getData());
            relaunch.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TASK);
            startActivity(relaunch);
            finish();
        }
    }

    @Override
    protected Uri getLaunchingUrl() {
        Uri uri = super.getLaunchingUrl();
        if (uri == null || uri.toString().isEmpty()) {
            return Uri.parse("https://swapspace-psi.vercel.app/");
        }
        return uri;
    }
}
