package com.vivekshende.jarvis;

import android.app.Activity;
import android.content.Intent;
import android.graphics.Color;
import android.graphics.drawable.GradientDrawable;
import android.media.MediaPlayer;
import android.net.Uri;
import android.os.Bundle;
import android.view.Gravity;
import android.view.View;
import android.webkit.*;
import android.widget.*;
import java.io.*;

public class MainActivity extends Activity {
    private static final String APP_URL = "https://jarvis-zv7efv.v2.appdeploy.ai/";
    private static final int PICK_TEXT = 101, SAVE_TEXT = 102, PICK_MEDIA = 103, PICK_UPLOAD = 104;
    private LinearLayout root, content;
    private WebView webView;
    private ValueCallback<Uri[]> uploadCallback;
    private PermissionRequest pendingAudioPermissionRequest;
    private EditText editor;
    private Uri currentTextUri;
    private MediaPlayer audioPlayer;
    private VideoView videoView;
    private TextView status;
    private boolean onlineMode = false;

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        getWindow().setStatusBarColor(Color.rgb(8, 13, 27));
        getWindow().setNavigationBarColor(Color.rgb(8, 13, 27));
        showHome();
    }

    private int dp(int n) { return (int)(n * getResources().getDisplayMetrics().density + 0.5f); }

    private GradientDrawable shape(int color, int radius, int strokeColor) {
        GradientDrawable d = new GradientDrawable();
        d.setColor(color); d.setCornerRadius(dp(radius));
        if (strokeColor != 0) d.setStroke(dp(1), strokeColor);
        return d;
    }

    private TextView text(String value, int size, int color) {
        TextView t = new TextView(this); t.setText(value); t.setTextSize(size); t.setTextColor(color);
        t.setPadding(dp(4), dp(5), dp(4), dp(5)); t.setIncludeFontPadding(true);
        return t;
    }

    private Button button(String label, Runnable action) {
        Button b = new Button(this); b.setText(label); b.setAllCaps(false);
        b.setTextSize(14); b.setTextColor(Color.WHITE); b.setTypeface(null, 1);
        b.setMinHeight(dp(48)); b.setPadding(dp(16), dp(10), dp(16), dp(10));
        b.setBackground(shape(Color.rgb(24, 73, 120), 14, Color.rgb(42, 112, 170)));
        b.setElevation(dp(2)); b.setOnClickListener(v -> action.run()); return b;
    }

    private LinearLayout card() {
        LinearLayout box = new LinearLayout(this); box.setOrientation(LinearLayout.VERTICAL);
        box.setPadding(dp(16), dp(14), dp(16), dp(14));
        box.setBackground(shape(Color.rgb(17, 27, 47), 20, Color.rgb(35, 55, 82)));
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-1, -2);
        lp.setMargins(0, 0, 0, dp(14)); box.setLayoutParams(lp);
        return box;
    }

    private void addSection(String heading, String detail, Runnable action, String actionLabel) {
        LinearLayout item = card();
        TextView title = text(heading, 17, Color.WHITE); title.setTypeface(null, 1);
        item.addView(title);
        item.addView(text(detail, 13, Color.rgb(174, 190, 211)));
        Button b = button(actionLabel, action);
        LinearLayout.LayoutParams bp = new LinearLayout.LayoutParams(-1, -2);
        bp.topMargin = dp(10); item.addView(b, bp);
        content.addView(item);
    }

    private void base(String title) {
        root = new LinearLayout(this); root.setOrientation(LinearLayout.VERTICAL);
        root.setBackgroundColor(Color.rgb(7, 12, 24));
        LinearLayout bar = new LinearLayout(this); bar.setGravity(Gravity.CENTER_VERTICAL);
        bar.setPadding(dp(16), dp(12), dp(16), dp(12));
        bar.setBackgroundColor(Color.rgb(10, 19, 36));
        LinearLayout identity = new LinearLayout(this); identity.setOrientation(LinearLayout.VERTICAL);
        TextView brand = text("JARVIS", 20, Color.WHITE); brand.setTypeface(null, 1);
        TextView sub = text(title, 10, Color.rgb(88, 190, 255));
        identity.addView(brand); identity.addView(sub);
        bar.addView(identity, new LinearLayout.LayoutParams(0, -2, 1));
        Button home = button("Home", this::showHome);
        home.setTextSize(12); home.setMinHeight(dp(40)); home.setPadding(dp(10), 0, dp(10), 0);
        bar.addView(home);
        Button mode = button(onlineMode ? "Online" : "Offline", this::toggleMode);
        mode.setTextSize(12); mode.setMinHeight(dp(40)); mode.setPadding(dp(10), 0, dp(10), 0);
        LinearLayout.LayoutParams mp = new LinearLayout.LayoutParams(-2, -2);
        mp.leftMargin = dp(8); bar.addView(mode, mp);
        root.addView(bar);
        View line = new View(this); line.setBackgroundColor(Color.rgb(28, 48, 73));
        root.addView(line, new LinearLayout.LayoutParams(-1, dp(1)));
        ScrollView scroll = new ScrollView(this);
        scroll.setFillViewport(true);
        content = new LinearLayout(this); content.setPadding(dp(16), dp(18), dp(16), dp(22));
        content.setOrientation(LinearLayout.VERTICAL); scroll.addView(content);
        root.addView(scroll, new LinearLayout.LayoutParams(-1, 0, 1));
        status = text("LOCAL TOOLS READY  •  Cloud AI requires internet", 11, Color.rgb(147,197,253));
        status.setPadding(dp(16), dp(12), dp(16), dp(12));
        status.setBackgroundColor(Color.rgb(10, 19, 36));
        root.addView(status); setContentView(root);
    }

    private void disposeWebView() {
        if (webView != null) {
            webView.stopLoading();
            webView.setWebChromeClient(null);
            webView.setWebViewClient(new WebViewClient());
            webView.destroy();
            webView = null;
        }
    }

    private void toggleMode() {
        if (onlineMode) showHome(); else showOnline();
    }

    private void showHome() {
        onlineMode = false;
        disposeWebView();
        stopMedia();
        base("PERSONAL AI ASSISTANT");

        LinearLayout hero = card();
        hero.setBackground(shape(Color.rgb(13, 39, 68), 24, Color.rgb(34, 116, 174)));
        TextView eyebrow = text("YOUR PERSONAL AI WORKSPACE", 10, Color.rgb(87, 202, 255));
        eyebrow.setTypeface(null, 1); hero.addView(eyebrow);
        TextView headline = text("Hello. I'm JARVIS.", 27, Color.WHITE);
        headline.setTypeface(null, 1); headline.setPadding(0, dp(8), 0, dp(4));
        hero.addView(headline);
        hero.addView(text("Choose what you want to do. Your local tools stay available without internet.", 14, Color.rgb(205, 220, 238)));
        Button launch = button("Open AI Assistant  →", this::showOnline);
        LinearLayout.LayoutParams launchLp = new LinearLayout.LayoutParams(-1, -2);
        launchLp.topMargin = dp(14); hero.addView(launch, launchLp);
        content.addView(hero);

        LinearLayout state = card();
        state.setOrientation(LinearLayout.HORIZONTAL);
        TextView dot = text("●", 17, Color.rgb(74, 222, 128));
        state.addView(dot);
        LinearLayout stateText = new LinearLayout(this); stateText.setOrientation(LinearLayout.VERTICAL);
        TextView stateTitle = text("OFFLINE MODE", 13, Color.WHITE); stateTitle.setTypeface(null, 1);
        stateText.addView(stateTitle);
        stateText.addView(text("Download Qwen3 0.6B once, then chat offline without internet.", 12, Color.rgb(174,190,211)));
        LinearLayout.LayoutParams stp = new LinearLayout.LayoutParams(0, -2, 1);
        stp.leftMargin = dp(10); state.addView(stateText, stp);
        Button online = button("Go Online", this::showOnline);
        online.setTextSize(12); state.addView(online);
        content.addView(state);

        TextView toolsTitle = text("QUICK TOOLS", 12, Color.rgb(88,190,255));
        toolsTitle.setTypeface(null, 1); toolsTitle.setPadding(dp(2), dp(4), 0, dp(10));
        content.addView(toolsTitle);
        addSection("🧠  Offline AI Chat", "Download the compact Qwen3 model once. After setup, ask questions and chat without internet.", () -> startActivity(new Intent(this, OfflineAiActivity.class)), "Open Offline AI");
        addSection("📁  Files & Documents", "Open and edit plain-text files. Open PDF and Office documents in a compatible app.", this::pickText, "Open text file");
        addSection("🎬  Media Player", "Play audio and video stored on your phone using Android-supported formats.", this::pickMedia, "Choose media");
        addSection("📝  Create a Note", "Write a note and save it as a text file on your device.", this::newText, "Create new note");
        addSection("📄  PDF & Office Viewer", "Choose a PDF, Word, Excel or PowerPoint file and open it in an installed viewer.", this::pickDocument, "Browse documents");

        LinearLayout note = card();
        note.addView(text("WHAT WORKS OFFLINE", 13, Color.WHITE));
        note.addView(text("Text file editing and local media playback. PDF / Office viewing depends on compatible apps installed on your phone.", 12, Color.rgb(174,190,211)));
        note.addView(text("WHAT NEEDS INTERNET", 13, Color.WHITE));
        note.addView(text("Cloud AI and web research need internet. Offline AI works after the Qwen3 model is downloaded once.", 12, Color.rgb(174,190,211)));
        content.addView(note);
    }
    private void showOnline() {
        onlineMode = true;
        disposeWebView();
        stopMedia();
        base("ONLINE DASHBOARD");
        status.setText("Connecting to secure JARVIS web app…");
        webView = new WebView(this);
        WebSettings s = webView.getSettings(); s.setJavaScriptEnabled(true); s.setDomStorageEnabled(true);
        s.setAllowFileAccess(false); s.setAllowContentAccess(true); s.setMediaPlaybackRequiresUserGesture(true);
        webView.setBackgroundColor(Color.rgb(8,13,27));
        webView.setWebViewClient(new WebViewClient() {
            @Override public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                Uri u=request.getUrl();
                boolean trustedHost = "jarvis-zv7efv.v2.appdeploy.ai".equals(u.getHost())
                    || "jarvis-cloud-0s16.onrender.com".equals(u.getHost());
                if ("https".equals(u.getScheme()) && trustedHost && (u.getPort() == -1 || u.getPort() == 443)
                        && u.getUserInfo() == null) return false;
                if ("https".equals(u.getScheme()) && u.getHost() != null && u.getUserInfo() == null) {
                    try { startActivity(new Intent(Intent.ACTION_VIEW,u)); } catch(Exception ignored) {}
                }
                return true;
            }
            @Override public void onPageFinished(WebView view,String url) { status.setText("Online dashboard loaded • Home returns to offline tools"); }
            @Override public void onReceivedError(WebView view,WebResourceRequest request,WebResourceError error) {
                if(request.isForMainFrame()) status.setText("Offline / connection error. Your local tools remain available from Home.");
            }
        });
        webView.setWebChromeClient(new WebChromeClient() {
            @Override public boolean onShowFileChooser(WebView view, ValueCallback<Uri[]> callback, FileChooserParams params) {
                if(uploadCallback!=null) uploadCallback.onReceiveValue(null);
                uploadCallback=callback;
                try { startActivityForResult(params.createIntent(),PICK_UPLOAD); return true; }
                catch(Exception e) { uploadCallback=null; return false; }
            }
            @Override public void onPermissionRequest(PermissionRequest request) {
                runOnUiThread(() -> {
                    if (!isTrustedAudioRequest(request)) {
                        request.deny();
                        return;
                    }
                    if (checkSelfPermission(android.Manifest.permission.RECORD_AUDIO)
                            == android.content.pm.PackageManager.PERMISSION_GRANTED) {
                        request.grant(new String[] { PermissionRequest.RESOURCE_AUDIO_CAPTURE });
                        return;
                    }
                    if (pendingAudioPermissionRequest != null) pendingAudioPermissionRequest.deny();
                    pendingAudioPermissionRequest = request;
                    requestPermissions(new String[] { android.Manifest.permission.RECORD_AUDIO }, 702);
                });
            }
            @Override public void onPermissionRequestCanceled(PermissionRequest request) {
                runOnUiThread(() -> {
                    if (pendingAudioPermissionRequest == request) pendingAudioPermissionRequest = null;
                });
            }
        });
        root.removeViewAt(1);
        root.addView(webView, 1, new LinearLayout.LayoutParams(-1, 0, 1));
        webView.loadUrl(APP_URL);
    }

    private boolean isTrustedAudioRequest(PermissionRequest request) {
        Uri origin = Uri.parse(request.getOrigin().toString());
        String[] resources = request.getResources();
        return resources != null && "https".equals(origin.getScheme())
            && (origin.getPort() == -1 || origin.getPort() == 443)
            && origin.getUserInfo() == null
            && ("jarvis-zv7efv.v2.appdeploy.ai".equals(origin.getHost())
                || "jarvis-cloud-0s16.onrender.com".equals(origin.getHost()))
            && resources.length == 1
            && PermissionRequest.RESOURCE_AUDIO_CAPTURE.equals(resources[0]);
    }

    @Override public void onRequestPermissionsResult(int requestCode, String[] permissions, int[] grantResults) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults);
        if (requestCode != 702) return;
        PermissionRequest pending = pendingAudioPermissionRequest;
        pendingAudioPermissionRequest = null;
        if (pending == null) return;
        if (grantResults.length > 0
                && grantResults[0] == android.content.pm.PackageManager.PERMISSION_GRANTED
                && isTrustedAudioRequest(pending)) {
            pending.grant(new String[] { PermissionRequest.RESOURCE_AUDIO_CAPTURE });
        } else {
            pending.deny();
        }
    }

    private void pickText() {
        Intent i=new Intent(Intent.ACTION_OPEN_DOCUMENT); i.setType("text/*"); i.addCategory(Intent.CATEGORY_OPENABLE);
        startActivityForResult(i,PICK_TEXT);
    }

    private void newText() {
        currentTextUri=null; showEditor("New text file",""); 
    }

    private void showEditor(String name,String value) {
        stopMedia(); base("TEXT READER / EDITOR");
        content.addView(text(name,18,Color.WHITE));
        editor=new EditText(this); editor.setText(value); editor.setTextColor(Color.WHITE);
        editor.setHintTextColor(Color.GRAY); editor.setHint("Type or edit plain text here");
        editor.setGravity(Gravity.TOP|Gravity.START); editor.setMinLines(12);
        editor.setInputType(android.text.InputType.TYPE_CLASS_TEXT|android.text.InputType.TYPE_TEXT_FLAG_MULTI_LINE|android.text.InputType.TYPE_TEXT_FLAG_CAP_SENTENCES);
        content.addView(editor,new LinearLayout.LayoutParams(-1,dp(300)));
        content.addView(button("Save as File",()->{
            Intent i=new Intent(Intent.ACTION_CREATE_DOCUMENT); i.addCategory(Intent.CATEGORY_OPENABLE);
            i.setType("text/plain"); i.putExtra(Intent.EXTRA_TITLE,"jarvis-notes.txt"); startActivityForResult(i,SAVE_TEXT);
        }));
        content.addView(text("Plain text only. Original formatting for DOCX/XLSX/PDF is not edited by this tool.",12,Color.LTGRAY));
    }

    private void pickDocument() {
        Intent i=new Intent(Intent.ACTION_OPEN_DOCUMENT); i.setType("*/*"); i.addCategory(Intent.CATEGORY_OPENABLE);
        i.putExtra(Intent.EXTRA_MIME_TYPES,new String[]{"application/pdf","application/msword","application/vnd.openxmlformats-officedocument.wordprocessingml.document","application/vnd.ms-excel","application/vnd.openxmlformats-officedocument.spreadsheetml.sheet","application/vnd.ms-powerpoint","application/vnd.openxmlformats-officedocument.presentationml.presentation"});
        try { startActivityForResult(i,PICK_MEDIA); } catch(Exception e) { status.setText("No document picker is available on this device."); }
    }

    private void pickMedia() {
        Intent i=new Intent(Intent.ACTION_OPEN_DOCUMENT); i.setType("*/*"); i.addCategory(Intent.CATEGORY_OPENABLE);
        i.putExtra(Intent.EXTRA_MIME_TYPES,new String[]{"audio/*","video/*"}); startActivityForResult(i,PICK_MEDIA);
    }

    private void playMedia(Uri uri) {
        stopMedia(); base("LOCAL MEDIA PLAYER");
        content.addView(text(uri.getLastPathSegment()==null?"Selected media":uri.getLastPathSegment(),16,Color.WHITE));
        String type=getContentResolver().getType(uri);
        if(type!=null && type.startsWith("video/")) {
            videoView=new VideoView(this); videoView.setVideoURI(uri);
            MediaController controller=new MediaController(this); controller.setAnchorView(videoView); videoView.setMediaController(controller);
            content.addView(videoView,new LinearLayout.LayoutParams(-1,dp(300))); videoView.start();
        } else {
            content.addView(text("Audio playback",18,Color.WHITE));
            Button play=button("Play",()->{ try { if(audioPlayer==null) { audioPlayer=new MediaPlayer(); audioPlayer.setDataSource(this,uri); audioPlayer.setOnPreparedListener(mp->{mp.start();status.setText("Playing local audio");}); audioPlayer.setOnCompletionListener(mp->status.setText("Playback complete")); audioPlayer.prepareAsync(); } else if(!audioPlayer.isPlaying()) audioPlayer.start(); } catch(Exception e) { status.setText("Cannot play this format on this Android device."); }});
            content.addView(play);
            content.addView(button("Pause",()->{if(audioPlayer!=null&&audioPlayer.isPlaying())audioPlayer.pause();}));
            content.addView(button("Stop",this::stopMedia));
        }
        content.addView(text("Playback uses Android-supported formats and codecs. No media is uploaded by these local playback controls.",12,Color.LTGRAY));
    }

    private void stopMedia() {
        if(videoView!=null) { try { videoView.stopPlayback(); } catch(Exception ignored) {} videoView=null; }
        if(audioPlayer!=null) { try { audioPlayer.stop(); } catch(Exception ignored) {} try { audioPlayer.release(); } catch(Exception ignored) {} audioPlayer=null; }
    }

    private String readText(Uri uri) throws Exception {
        StringBuilder out=new StringBuilder();
        try(BufferedReader reader=new BufferedReader(new InputStreamReader(getContentResolver().openInputStream(uri),java.nio.charset.StandardCharsets.UTF_8))) {
            char[] buf=new char[4096]; int n; int total=0;
            while((n=reader.read(buf))!=-1 && total<2*1024*1024) { out.append(buf,0,n); total+=n; }
        }
        return out.toString();
    }

    private void writeText(Uri uri,String value) throws Exception {
        try(OutputStream out=getContentResolver().openOutputStream(uri,"wt")) {
            if(out==null) throw new IOException("Unable to open output");
            out.write(value.getBytes(java.nio.charset.StandardCharsets.UTF_8));
        }
    }

    @Override protected void onActivityResult(int requestCode,int resultCode,Intent data) {
        super.onActivityResult(requestCode,resultCode,data);
        if(requestCode==PICK_UPLOAD) {
            if(uploadCallback!=null) { uploadCallback.onReceiveValue(resultCode==RESULT_OK&&data!=null&&data.getData()!=null?new Uri[]{data.getData()}:null); uploadCallback=null; }
            return;
        }
        if(resultCode!=RESULT_OK||data==null||data.getData()==null) return;
        Uri uri=data.getData();
        try {
            if(requestCode==PICK_TEXT) {
                currentTextUri=uri;
                String name=uri.getLastPathSegment()==null?"Selected text file":uri.getLastPathSegment();
                showEditor(name,readText(uri));
                content.addView(button("Overwrite Opened File",()->{
                    try { writeText(currentTextUri,editor.getText().toString()); status.setText("Saved changes to the selected file."); }
                    catch(Exception e) { status.setText("Save failed. Use Save as File instead."); }
                }),1);
            } else if(requestCode==SAVE_TEXT) {
                writeText(uri,editor==null?"":editor.getText().toString()); status.setText("File saved successfully.");
            } else if(requestCode==PICK_MEDIA) {
                String mime=getContentResolver().getType(uri);
                if(mime!=null&&(mime.startsWith("audio/")||mime.startsWith("video/"))) playMedia(uri);
                else {
                    try { Intent view=new Intent(Intent.ACTION_VIEW); view.setDataAndType(uri,mime==null?"*/*":mime); view.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION); startActivity(view); }
                    catch(Exception e) { status.setText("No compatible document viewer is installed."); }
                }
            }
        } catch(Exception e) { status.setText("Could not open this file. Try a smaller UTF-8 text file or a compatible viewer."); }
    }

    @Override public void onBackPressed() {
        if(webView!=null && webView.canGoBack()) webView.goBack(); else showHome();
    }
    @Override protected void onDestroy() {
        if(uploadCallback!=null) uploadCallback.onReceiveValue(null);
        if(pendingAudioPermissionRequest!=null) { pendingAudioPermissionRequest.deny(); pendingAudioPermissionRequest=null; }
        disposeWebView();
        stopMedia(); super.onDestroy();
    }
}