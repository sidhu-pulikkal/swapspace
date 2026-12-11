package app.swapspace.mangaluru;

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
    protected Uri getLaunchingUrl() {
        Uri uri = super.getLaunchingUrl();
        if (uri == null || uri.toString().isEmpty()) {
            return Uri.parse("https://swapspace-psi.vercel.app/");
        }
        return uri;
    }
}
