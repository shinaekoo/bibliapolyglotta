package kr.bible.connect;

import android.app.Application;
import android.util.Log;

import com.posthog.PostHog;
import com.posthog.android.PostHogAndroid;
import com.posthog.android.PostHogAndroidConfig;

public class ConnectBibleApplication extends Application {
    @Override
    public void onCreate() {
        super.onCreate();

        // Read the project token optionally and never call PostHogAndroid.setup with a blank key,
        // so unconfigured builds skip SDK initialization cleanly.
        String token = BuildConfig.POSTHOG_PROJECT_TOKEN;
        if (token == null || token.trim().isEmpty()) {
            if (BuildConfig.DEBUG) {
                Log.e("PostHog",
                        "POSTHOG_PROJECT_TOKEN variable required by PostHog is missing or un-configured, this causes events to be silently missed. This error stops appearing once POSTHOG_PROJECT_TOKEN is configured");
            }
            return;
        }

        PostHogAndroidConfig config = new PostHogAndroidConfig(token.trim(), BuildConfig.POSTHOG_HOST);
        config.setDebug(BuildConfig.DEBUG);
        config.getErrorTrackingConfig().setAutoCapture(true);

        // PostHog Logs: only lines emitted through PostHog.Companion.getLogger() are exported.
        // Existing android.util.Log output is not captured.
        config.getLogs().setServiceName("connect-bible-android");
        config.getLogs().setEnvironment(BuildConfig.DEBUG ? "development" : "production");
        config.getLogs().setServiceVersion(BuildConfig.VERSION_NAME);

        PostHogAndroid.Companion.setup(this, config);

        try {
            PostHog.Companion.getLogger().info("application started", null);
        } catch (Throwable ignored) {
            // logging must never affect app startup
        }
    }
}
