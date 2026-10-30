package com.vivekshende.jarvis;

import android.app.Activity;
import android.content.Intent;
import android.graphics.Color;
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
        if (android.os.Build.VERSION.SDK_INT >= 23
                && checkSelfPermission(android.Manifest.permission.RECORD_AUDIO)
                    != android.content.pm.PackageManager.PERMISSION_GRANTED) {
            requestPermissions(new String[] { android.Manifest.permission.RECORD_AUDIO }, 702);
        }
        showHome();
    }

    private int dp(int n) { return (int)(n * getResources().getDisplayMetrics().density + 0.5f); }

    private TextView text(String value, int size, int color) {
        TextView t = new TextView(this); t.setText(value); t.setTextSize(size); t.setTextColor(color);
        t.setPadding(dp(12), dp(8), dp(12), dp(8)); return t;
    }

    private Button button(String label, Runnable action) {
        Button b = new Button(this); b.setText(label);
        b.setOnClickListener(v -> action.run()); return b;
    }

    private void base(String title) {
        root = new LinearLayout(this); root.setOrientation(LinearLayout.VERTICAL);
        root.setBackgroundColor(Color.rgb(8, 13, 27));
        LinearLayout bar = new LinearLayout(this); bar.setGravity(Gravity.CENTER_VERTICAL);
        TextView brand = text("JARVIS  •  " + title, 18, Color.WHITE);
        brand.setTypeface(null, 1); bar.addView(brand, new LinearLayout.LayoutParams(0, -2, 1));
        bar.addView(button("Home", this::showHome));
        bar.addView(button(onlineMode ? "Go Offline" : "Go Online", this::toggleMode));
        root.addView(bar);
        ScrollView scroll = new ScrollView(this);
        content = new LinearLayout(this); content.setPadding(dp(12), dp(10), dp(12), dp(18));
        content.setOrientation(LinearLayout.VERTICAL); scroll.addView(content);
        root.addView(scroll, new LinearLayout.LayoutParams(-1, 0, 1));
        status = text("Offline tools work on this phone; cloud AI needs internet.", 12, Color.rgb(147,197,253));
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
        base("OFFLINE + ONLINE");
        content.addView(text("Your assistant, even when the network is unavailable", 22, Color.WHITE));
        content.addView(text("ONLINE", 13, Color.rgb(56,189,248)));
        content.addView(button("Open JARVIS AI Dashboard", this::showOnline));
        content.addView(button("Offline Bluetooth Mesh Chat", () -> startActivity(new Intent(this, MeshChatActivity.class))));
        content.addView(text("Uses the live JARVIS web app. AI answers, research and cloud integrations require a working connection and configured provider.", 13, Color.LTGRAY));
        content.addView(text("OFFLINE TOOLS", 13, Color.rgb(56,189,248)));
        content.addView(button("Open / Edit a Text File", this::pickText));
        content.addView(button("Save Text as a New File", this::newText));
        content.addView(button("Play Audio or Video from Phone", this::pickMedia));
        content.addView(button("Open PDF / Office Document", this::pickDocument));
        content.addView(text("Offline limits: this build does not bundle a local AI model. PDF and Office files open in a compatible app if installed. Text editing supports plain-text files; it does not preserve Word/Excel formatting.", 13, Color.LTGRAY));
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
                if ("https".equals(u.getScheme()) && ("jarvis-zv7efv.v2.appdeploy.ai".equals(u.getHost()) || "jarvis-cloud-0s16.onrender.com".equals(u.getHost()))) return false;
                try { startActivity(new Intent(Intent.ACTION_VIEW,u)); } catch(Exception ignored) {}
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
                    Uri origin = Uri.parse(request.getOrigin().toString());
                    boolean trusted = "https".equals(origin.getScheme())
                        && ("jarvis-zv7efv.v2.appdeploy.ai".equals(origin.getHost())
                            || "jarvis-cloud-0s16.onrender.com".equals(origin.getHost()));
                    if (trusted && request.getResources().length == 1
                            && PermissionRequest.RESOURCE_AUDIO_CAPTURE.equals(request.getResources()[0])
                            && android.os.Build.VERSION.SDK_INT >= 23
                            && checkSelfPermission(android.Manifest.permission.RECORD_AUDIO) == android.content.pm.PackageManager.PERMISSION_GRANTED) {
                        request.grant(new String[] { PermissionRequest.RESOURCE_AUDIO_CAPTURE });
                    } else request.deny();
                });
            }
        });
        root.removeViewAt(1);
        root.addView(webView, 1, new LinearLayout.LayoutParams(-1, 0, 1));
        webView.loadUrl(APP_URL);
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
        disposeWebView();
        stopMedia(); super.onDestroy();
    }
}