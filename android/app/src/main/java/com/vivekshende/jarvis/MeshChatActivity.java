package com.vivekshende.jarvis;

import android.Manifest;
import android.app.Activity;
import android.content.pm.PackageManager;
import android.os.Build;
import android.os.Bundle;
import android.graphics.Color;
import android.view.Gravity;
import android.widget.*;
import com.google.android.gms.nearby.Nearby;
import com.google.android.gms.nearby.connection.*;
import com.google.android.gms.tasks.OnFailureListener;
import org.json.JSONObject;
import java.nio.charset.StandardCharsets;
import java.util.*;
import java.util.concurrent.ConcurrentHashMap;

/**
 * Nearby Connections based, internet-independent local chat.
 * Relays messages between currently connected peers; it is not a global
 * store-and-forward network and requires nearby devices to run JARVIS.
 */
public class MeshChatActivity extends Activity {
    private static final int REQ_NEARBY = 880;
    private static final String SERVICE_ID = "com.vivekshende.jarvis.mesh";
    private ConnectionsClient client;
    private final Set<String> connected = ConcurrentHashMap.newKeySet();
    private final Set<String> seen = Collections.newSetFromMap(new ConcurrentHashMap<String, Boolean>());
    private final ArrayDeque<String> seenOrder = new ArrayDeque<>();
    private LinearLayout messages;
    private TextView status, peers;
    private EditText input;
    private boolean active;

    private final PayloadCallback payloadCallback = new PayloadCallback() {
        @Override public void onPayloadReceived(String endpointId, Payload payload) {
            if (payload.getType() != Payload.Type.BYTES || payload.asBytes() == null) return;
            try {
                JSONObject msg = new JSONObject(new String(payload.asBytes(), StandardCharsets.UTF_8));
                String id = msg.optString("id", "");
                String body = msg.optString("text", "");
                String sender = msg.optString("sender", "Nearby peer");
                if (id.isEmpty() || body.isEmpty() || !remember(id)) return;
                runOnUiThread(() -> addMessage(sender + ": " + body));
                relay(payload, endpointId);
            } catch (Exception ignored) { }
        }
        @Override public void onPayloadTransferUpdate(String endpointId, PayloadTransferUpdate update) { }
    };

    private final ConnectionLifecycleCallback lifecycle = new ConnectionLifecycleCallback() {
        @Override public void onConnectionInitiated(String endpointId, ConnectionInfo info) {
            client.acceptConnection(endpointId, payloadCallback)
                .addOnFailureListener(e -> setStatus("Could not accept nearby connection: " + safe(e)));
        }
        @Override public void onConnectionResult(String endpointId, ConnectionResolution result) {
            if (result.getStatus().isSuccess()) {
                connected.add(endpointId);
                runOnUiThread(() -> { updatePeers(); setStatus("Connected to nearby JARVIS device(s). Internet is not required."); });
            } else setStatus("Connection failed: " + result.getStatus().getStatusCode());
        }
        @Override public void onDisconnected(String endpointId) {
            connected.remove(endpointId);
            runOnUiThread(() -> { updatePeers(); setStatus("A nearby device disconnected."); });
        }
    };

    private final EndpointDiscoveryCallback discovery = new EndpointDiscoveryCallback() {
        @Override public void onEndpointFound(String endpointId, DiscoveredEndpointInfo info) {
            client.requestConnection("JARVIS-" + android.os.Build.MODEL, endpointId, lifecycle)
                .addOnFailureListener(e -> setStatus("Peer connection request failed: " + safe(e)));
        }
        @Override public void onEndpointLost(String endpointId) { }
    };

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        client = Nearby.getConnectionsClient(this);
        getWindow().setStatusBarColor(Color.rgb(8,13,27));
        getWindow().setNavigationBarColor(Color.rgb(8,13,27));
        buildUi();
    }

    private int dp(int n) { return (int)(n * getResources().getDisplayMetrics().density + .5f); }
    private TextView label(String value, int size) {
        TextView t = new TextView(this); t.setText(value); t.setTextColor(Color.WHITE); t.setTextSize(size);
        t.setPadding(dp(8),dp(6),dp(8),dp(6)); return t;
    }
    private Button btn(String value, Runnable action) {
        Button b = new Button(this); b.setText(value); b.setOnClickListener(v -> action.run()); return b;
    }
    private void buildUi() {
        LinearLayout root = new LinearLayout(this); root.setOrientation(LinearLayout.VERTICAL);
        root.setPadding(dp(12),dp(10),dp(12),dp(12)); root.setBackgroundColor(Color.rgb(8,13,27));
        TextView title = label("JARVIS • OFFLINE MESH CHAT",20); title.setGravity(Gravity.CENTER);
        root.addView(title);
        status = label("Nearby chat is stopped.",13); root.addView(status);
        peers = label("Connected peers: 0",13); root.addView(peers);
        root.addView(btn("Start Nearby Mesh", this::requestAndStart));
        root.addView(btn("Stop Nearby Mesh", this::stopMesh));
        ScrollView scroll = new ScrollView(this);
        messages = new LinearLayout(this); messages.setOrientation(LinearLayout.VERTICAL);
        messages.setPadding(0,dp(8),0,dp(8)); scroll.addView(messages);
        root.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));
        input = new EditText(this); input.setSingleLine(true); input.setHint("Message nearby JARVIS users");
        root.addView(input);
        root.addView(btn("Send to Connected Peers", this::sendMessage));
        root.addView(label("Works only between nearby devices running a compatible JARVIS build with Bluetooth/Wi-Fi radios enabled. Messages are relayed only through currently connected JARVIS peers; no internet, account, global relay, Nostr sync, or guaranteed delivery is provided.",11));
        root.addView(btn("Back", this::finish));
        setContentView(root);
    }

    private void requestAndStart() {
        ArrayList<String> missing = new ArrayList<>();
        if (Build.VERSION.SDK_INT >= 31) {
            addIfMissing(missing, Manifest.permission.BLUETOOTH_SCAN);
            addIfMissing(missing, Manifest.permission.BLUETOOTH_ADVERTISE);
            addIfMissing(missing, Manifest.permission.BLUETOOTH_CONNECT);
        }
        if (Build.VERSION.SDK_INT >= 23 && Build.VERSION.SDK_INT <= 32)
            addIfMissing(missing, Manifest.permission.ACCESS_FINE_LOCATION);
        if (Build.VERSION.SDK_INT >= 33)
            addIfMissing(missing, Manifest.permission.NEARBY_WIFI_DEVICES);
        if (!missing.isEmpty()) {
            requestPermissions(missing.toArray(new String[0]), REQ_NEARBY);
            return;
        }
        startMesh();
    }
    private void addIfMissing(List<String> list, String permission) {
        if (checkSelfPermission(permission) != PackageManager.PERMISSION_GRANTED) list.add(permission);
    }
    @Override public void onRequestPermissionsResult(int requestCode, String[] permissions, int[] results) {
        super.onRequestPermissionsResult(requestCode, permissions, results);
        if (requestCode != REQ_NEARBY) return;
        for (int result : results) if (result != PackageManager.PERMISSION_GRANTED) {
            setStatus("Nearby permissions were not granted. Mesh chat cannot start."); return;
        }
        startMesh();
    }
    private void startMesh() {
        if (active) { setStatus("Nearby mesh is already running."); return; }
        active = true;
        AdvertisingOptions advertising = new AdvertisingOptions.Builder().setStrategy(Strategy.P2P_CLUSTER).build();
        DiscoveryOptions discovering = new DiscoveryOptions.Builder().setStrategy(Strategy.P2P_CLUSTER).build();
        client.startAdvertising("JARVIS-" + Build.MODEL, SERVICE_ID, lifecycle, advertising)
            .addOnSuccessListener(v -> setStatus("Advertising for nearby JARVIS peers…"))
            .addOnFailureListener(e -> setStatus("Advertising unavailable: " + safe(e)));
        client.startDiscovery(SERVICE_ID, discovery, discovering)
            .addOnSuccessListener(v -> setStatus("Searching nearby JARVIS peers…"))
            .addOnFailureListener(e -> setStatus("Discovery unavailable: " + safe(e)));
    }
    private void stopMesh() {
        active = false;
        if (client != null) {
            client.stopAdvertising(); client.stopDiscovery(); client.stopAllEndpoints();
        }
        connected.clear(); runOnUiThread(() -> { updatePeers(); setStatus("Nearby mesh stopped."); });
    }
    private void sendMessage() {
        String body = input.getText().toString().trim();
        if (body.isEmpty()) return;
        if (connected.isEmpty()) { setStatus("No connected peers. Start Nearby Mesh and wait for a peer."); return; }
        try {
            JSONObject obj = new JSONObject(); String id = UUID.randomUUID().toString();
            obj.put("id", id); obj.put("sender", "JARVIS-" + Build.MODEL); obj.put("text", body);
            byte[] bytes = obj.toString().getBytes(StandardCharsets.UTF_8);
            remember(id); Payload payload = Payload.fromBytes(bytes);
            for (String endpoint : new ArrayList<>(connected))
                client.sendPayload(endpoint, payload).addOnFailureListener(e -> setStatus("Send failed: " + safe(e)));
            addMessage("You: " + body); input.setText("");
        } catch (Exception e) { setStatus("Message could not be prepared."); }
    }
    private void relay(Payload payload, String sourceEndpoint) {
        for (String endpoint : new ArrayList<>(connected)) {
            if (!endpoint.equals(sourceEndpoint)) client.sendPayload(endpoint, Payload.fromBytes(payload.asBytes()));
        }
    }
    private synchronized boolean remember(String id) {
        if (!seen.add(id)) return false;
        seenOrder.addLast(id);
        while (seenOrder.size() > 500) seen.remove(seenOrder.removeFirst());
        return true;
    }
    private void addMessage(String message) {
        runOnUiThread(() -> { TextView t=label(message,14); t.setBackgroundColor(Color.rgb(20,30,50)); messages.addView(t); });
    }
    private void updatePeers() { peers.setText("Connected peers: " + connected.size()); }
    private void setStatus(String value) { runOnUiThread(() -> { if(status!=null) status.setText(value); }); }
    private String safe(Exception e) { String m=e.getMessage(); return m==null?"unknown error":m; }
    @Override protected void onDestroy() { stopMesh(); super.onDestroy(); }
}
