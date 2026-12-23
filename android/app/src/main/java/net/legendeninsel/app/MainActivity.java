package net.legendeninsel.app;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Intent;
import android.content.SharedPreferences;
import android.net.Uri;
import android.os.Bundle;
import android.text.InputType;
import android.view.ViewGroup;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.EditText;
import android.widget.FrameLayout;

/** Die Legenden-Insel-App: ein Rahmen um die Website des Servers (Feed, Momente, Profil). */
public class MainActivity extends Activity {
    private static final String DEFAULT_URL = "https://app.legendeninsel.net";
    private static final int PICK = 41;
    private WebView web;
    private ValueCallback<Uri[]> chooser;
    private boolean errorShown;

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        FrameLayout root = new FrameLayout(this);
        root.setBackgroundColor(0xFF070F1D);
        web = new WebView(this);
        web.setBackgroundColor(0xFF070F1D);
        root.addView(web, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
        setContentView(root);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setAllowFileAccess(false);
        s.setMediaPlaybackRequiresUserGesture(true);
        web.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
                Uri u = r.getUrl();
                Uri home = Uri.parse(serverUrl());
                if (u.getHost() != null && u.getHost().equals(home.getHost())) return false;
                try { startActivity(new Intent(Intent.ACTION_VIEW, u)); } catch (Exception ignored) { }
                return true;
            }

            @Override
            public void onPageStarted(WebView v, String url, android.graphics.Bitmap f) { errorShown = false; }

            @Override
            public void onReceivedError(WebView v, WebResourceRequest r, WebResourceError e) {
                if (r.isForMainFrame() && !errorShown) { errorShown = true; showError(); }
            }
        });
        web.setWebChromeClient(new WebChromeClient() {
            @Override
            public boolean onShowFileChooser(WebView v, ValueCallback<Uri[]> cb, FileChooserParams p) {
                if (chooser != null) chooser.onReceiveValue(null);
                chooser = cb;
                try {
                    startActivityForResult(p.createIntent(), PICK);
                } catch (Exception e) {
                    chooser = null;
                    return false;
                }
                return true;
            }
        });
        if (getPrefs().getString("url", null) == null) askUrl(true); else load();
    }

    private SharedPreferences getPrefs() { return getSharedPreferences("li", MODE_PRIVATE); }

    private String serverUrl() { return getPrefs().getString("url", DEFAULT_URL); }

    private void load() { web.loadUrl(serverUrl() + "/app"); }

    private void askUrl(boolean first) {
        final EditText in = new EditText(this);
        in.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_URI);
        in.setText(serverUrl());
        in.setSelectAllOnFocus(true);
        new AlertDialog.Builder(this)
                .setTitle("Adresse der Legenden Insel")
                .setMessage("Gib die Adresse ein, die dir der Server gibt.")
                .setView(in)
                .setCancelable(!first)
                .setPositiveButton("Weiter", (d, w) -> {
                    String u = in.getText().toString().trim().replaceAll("/+$", "");
                    if (!u.startsWith("http://") && !u.startsWith("https://")) u = "https://" + u;
                    getPrefs().edit().putString("url", u).apply();
                    load();
                })
                .show();
    }

    private void showError() {
        new AlertDialog.Builder(this)
                .setTitle("Keine Verbindung")
                .setMessage("Die Legenden Insel ist gerade nicht erreichbar. Pruefe dein Internet oder die Adresse.")
                .setPositiveButton("Neu laden", (d, w) -> load())
                .setNeutralButton("Adresse aendern", (d, w) -> askUrl(false))
                .setNegativeButton("Schliessen", null)
                .show();
    }

    @Override
    protected void onActivityResult(int req, int res, Intent data) {
        if (req == PICK && chooser != null) {
            chooser.onReceiveValue(res == RESULT_OK ? WebChromeClient.FileChooserParams.parseResult(res, data) : null);
            chooser = null;
        } else {
            super.onActivityResult(req, res, data);
        }
    }

    @Override
    public void onBackPressed() {
        if (web.canGoBack()) web.goBack(); else super.onBackPressed();
    }
}
