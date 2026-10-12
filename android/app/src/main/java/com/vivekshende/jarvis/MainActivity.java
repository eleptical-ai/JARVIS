package com.vivekshende.jarvis;

import android.app.Activity;
import android.os.Bundle;
import android.webkit.WebChromeClient;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.webkit.WebResourceRequest;
import android.net.Uri;
import android.view.View;
import android.widget.TextView;
import android.widget.LinearLayout;
import android.graphics.Color;

public class MainActivity extends Activity {
    private static final String APP_URL = "https://jarvis-cloud-0s16.onrender.com/";
    private WebView webView;

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setBackgroundColor(Color.rgb(9, 13, 24));
        TextView banner = new TextView(this);
        banner.setText("JARVIS  •  Connecting to cloud");
        banner.setTextColor(Color.WHITE);
        banner.setTextSize(14);
        banner.setPadding(16, 12, 16, 12);
        root.addView(banner);
        webView = new WebView(this);
        webView.getSettings().setJavaScriptEnabled(true);
        webView.getSettings().setDomStorageEnabled(true);
        webView.getSettings().setAllowFileAccess(false);
        webView.getSettings().setAllowContentAccess(false);
        webView.setWebViewClient(new WebViewClient() {
            @Override public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                Uri uri = request.getUrl();
                if ("https".equals(uri.getScheme()) && "jarvis-cloud-0s16.onrender.com".equals(uri.getHost())) return false;
                return true;
            }
            @Override public void onPageFinished(WebView view, String url) {
                banner.setText("JARVIS  •  " + (url.startsWith(APP_URL) ? "Cloud client" : "External page blocked"));
            }
        });
        webView.setWebChromeClient(new WebChromeClient());
        root.addView(webView, new LinearLayout.LayoutParams(-1, 0, 1));
        setContentView(root);
        if (state == null) webView.loadUrl(APP_URL); else webView.restoreState(state);
    }

    @Override protected void onSaveInstanceState(Bundle out) {
        if (webView != null) webView.saveState(out);
        super.onSaveInstanceState(out);
    }
    @Override public void onBackPressed() {
        if (webView != null && webView.canGoBack()) webView.goBack(); else super.onBackPressed();
    }
    @Override protected void onDestroy() {
        if (webView != null) webView.destroy();
        super.onDestroy();
    }
}
