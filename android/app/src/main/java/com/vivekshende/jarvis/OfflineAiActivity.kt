package com.vivekshende.jarvis

import android.app.Activity
import android.app.DownloadManager
import android.content.Context
import android.net.Uri
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.view.Gravity
import android.view.View
import android.widget.Button
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import android.graphics.Color
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import com.google.ai.edge.litertlm.Backend
import com.google.ai.edge.litertlm.Contents
import com.google.ai.edge.litertlm.Conversation
import com.google.ai.edge.litertlm.ConversationConfig
import com.google.ai.edge.litertlm.Engine
import com.google.ai.edge.litertlm.EngineConfig
import com.google.ai.edge.litertlm.SamplerConfig
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.cancel
import kotlinx.coroutines.flow.collect
import kotlinx.coroutines.launch
import java.io.File

/**
 * On-device JARVIS chat. The model is downloaded on demand and is never bundled
 * into the APK. CPU is the compatibility-first backend; the model works offline.
 */
class OfflineAiActivity : Activity() {
    companion object {
        private const val MODEL_FILE = "qwen3_0.6b_nothink_q4_block32_ekv1280.litertlm"
        // Pin the upstream model revision and its Git LFS SHA-256 to prevent mutable
        // branch downloads or corrupted model files from reaching the LiteRT runtime.
        private const val MODEL_REVISION = "6aa2daf8aba4aa456797fb8040b36a3948bcfda7"
        private const val MODEL_URL =
            "https://huggingface.co/litert-community/Qwen3-0.6B-int4/resolve/$MODEL_REVISION/$MODEL_FILE"
        private const val MODEL_SIZE_BYTES = 347251840L
        private const val MODEL_SHA256 =
            "2df6821ec12702dafd33915e7a1a1adc7c4b053f3672fd9555dfaf3a114c4139"
    }

    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.Main)
    private val handler = Handler(Looper.getMainLooper())
    private lateinit var messages: LinearLayout
    private lateinit var status: TextView
    private lateinit var input: EditText
    private lateinit var downloadButton: Button
    private lateinit var sendButton: Button
    private var downloadId = -1L
    private var engine: Engine? = null
    private var conversation: Conversation? = null
    private var loading = false

    private val modelFile: File
        get() = File(getExternalFilesDir(null) ?: filesDir, MODEL_FILE)

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        window.statusBarColor = Color.rgb(8, 13, 27)
        window.navigationBarColor = Color.rgb(8, 13, 27)
        buildUi()
        if (validModel()) {
            downloadButton.text = "Load offline model"
            status.text = "Model file found • integrity check runs before loading"
        } else {
            status.text = "First-time setup needs internet to download the 347 MB offline model."
        }
    }

    private fun dp(value: Int): Int = (value * resources.displayMetrics.density + 0.5f).toInt()

    private fun panel(color: Int, radius: Int): GradientDrawable =
        GradientDrawable().apply {
            setColor(color)
            cornerRadius = dp(radius).toFloat()
            setStroke(dp(1), Color.rgb(35, 55, 82))
        }

    private fun label(value: String, size: Float, color: Int, bold: Boolean = false) =
        TextView(this).apply {
            text = value
            textSize = size
            setTextColor(color)
            setPadding(dp(5), dp(5), dp(5), dp(5))
            if (bold) setTypeface(null, Typeface.BOLD)
        }

    private fun actionButton(value: String, callback: () -> Unit) =
        Button(this).apply {
            text = value
            isAllCaps = false
            textSize = 14f
            setTextColor(Color.WHITE)
            setBackground(panel(Color.rgb(24, 73, 120), 14))
            setOnClickListener { callback() }
            minHeight = dp(48)
        }

    private fun buildUi() {
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(16), dp(12), dp(16), dp(12))
            setBackgroundColor(Color.rgb(7, 12, 24))
        }
        val header = LinearLayout(this).apply { gravity = Gravity.CENTER_VERTICAL }
        header.addView(label("JARVIS • OFFLINE AI", 18f, Color.WHITE, true),
            LinearLayout.LayoutParams(0, -2, 1f))
        header.addView(actionButton("Home") { finish() })
        root.addView(header)

        status = label("Preparing offline AI…", 12f, Color.rgb(147, 197, 253)).apply {
            setBackground(panel(Color.rgb(17, 27, 47), 14))
        }
        val statusLp = LinearLayout.LayoutParams(-1, -2)
        statusLp.topMargin = dp(10)
        root.addView(status, statusLp)

        val downloadRow = LinearLayout(this).apply { gravity = Gravity.CENTER_VERTICAL }
        downloadButton = actionButton("Download offline model") { onModelButton() }
        downloadRow.addView(downloadButton, LinearLayout.LayoutParams(-1, -2))
        val downloadLp = LinearLayout.LayoutParams(-1, -2)
        downloadLp.topMargin = dp(8)
        root.addView(downloadRow, downloadLp)

        val scroll = ScrollView(this).apply { isFillViewport = true }
        messages = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(0, dp(12), 0, dp(12))
        }
        scroll.addView(messages)
        root.addView(scroll, LinearLayout.LayoutParams(-1, 0, 1f))

        input = EditText(this).apply {
            hint = "Ask JARVIS anything…"
            setTextColor(Color.WHITE)
            setHintTextColor(Color.GRAY)
            setPadding(dp(12), dp(10), dp(12), dp(10))
            setBackground(panel(Color.rgb(17, 27, 47), 14))
            minLines = 2
            maxLines = 5
        }
        root.addView(input, LinearLayout.LayoutParams(-1, -2))
        sendButton = actionButton("Send") { sendMessage() }
        val sendLp = LinearLayout.LayoutParams(-1, -2)
        sendLp.topMargin = dp(8)
        root.addView(sendButton, sendLp)

        setContentView(root)
        addMessage("JARVIS", "Your private on-device assistant. Download the model once; after that, chat works without internet.")
    }

    private fun addMessage(who: String, body: String) {
        val card = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(12), dp(8), dp(12), dp(8))
            background = panel(Color.rgb(17, 27, 47), 14)
        }
        card.addView(label(who, 11f, Color.rgb(88, 190, 255), true))
        card.addView(label(body, 14f, Color.WHITE))
        val lp = LinearLayout.LayoutParams(-1, -2)
        lp.bottomMargin = dp(8)
        messages.addView(card, lp)
        handler.post { (messages.parent as? ScrollView)?.fullScroll(View.FOCUS_DOWN) }
    }

    private fun validModel(): Boolean =
        modelFile.isFile && modelFile.length() == MODEL_SIZE_BYTES

    private fun onModelButton() {
        if (loading) return
        if (validModel()) {
            loadModel()
        } else {
            startModelDownload()
        }
    }

    private fun startModelDownload() {
        try {
            val request = DownloadManager.Request(Uri.parse(MODEL_URL))
                .setTitle("JARVIS offline AI model")
                .setDescription("Downloading Qwen3 0.6B INT4 • about 347 MB")
                .setNotificationVisibility(DownloadManager.Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED)
                .setAllowedOverMetered(true)
                .setAllowedOverRoaming(false)
                .setDestinationInExternalFilesDir(this, null, MODEL_FILE)
            val manager = getSystemService(Context.DOWNLOAD_SERVICE) as DownloadManager
            downloadId = manager.enqueue(request)
            downloadButton.isEnabled = false
            status.text = "Downloading model… keep internet on for the first download."
            pollDownload(manager)
        } catch (e: Exception) {
            downloadButton.isEnabled = true
            status.text = "Download could not start: ${e.message ?: "check internet and storage"}"
        }
    }

    private fun pollDownload(manager: DownloadManager) {
        handler.postDelayed(object : Runnable {
            override fun run() {
                if (isFinishing || downloadId < 0) return
                val query = DownloadManager.Query().setFilterById(downloadId)
                manager.query(query).use { cursor ->
                    if (cursor == null || !cursor.moveToFirst()) {
                        downloadButton.isEnabled = true
                        status.text = "Download status unavailable. Please try again."
                        return
                    }
                    val downloaded = cursor.getLong(cursor.getColumnIndexOrThrow(DownloadManager.COLUMN_BYTES_DOWNLOADED_SO_FAR))
                    val total = cursor.getLong(cursor.getColumnIndexOrThrow(DownloadManager.COLUMN_TOTAL_SIZE_BYTES))
                    val state = cursor.getInt(cursor.getColumnIndexOrThrow(DownloadManager.COLUMN_STATUS))
                    if (total > 0) {
                        val percent = (downloaded * 100 / total).toInt().coerceIn(0, 100)
                        status.text = "Downloading offline model… $percent% (${downloaded / (1024 * 1024)} / ${total / (1024 * 1024)} MB)"
                    }
                    when (state) {
                        DownloadManager.STATUS_SUCCESSFUL -> {
                            downloadId = -1
                            downloadButton.isEnabled = true
                            if (validModel()) {
                                status.text = "Download complete • loading offline AI…"
                                downloadButton.text = "Load offline model"
                                loadModel()
                            } else {
                                modelFile.delete()
                                downloadButton.text = "Download offline model"
                                status.text = "Downloaded file failed size validation. Please retry."
                            }
                            return
                        }
                        DownloadManager.STATUS_FAILED -> {
                            val reason = cursor.getInt(cursor.getColumnIndexOrThrow(DownloadManager.COLUMN_REASON))
                            downloadId = -1
                            downloadButton.isEnabled = true
                            status.text = "Download failed (code $reason). Tap to retry."
                            return
                        }
                        else -> handler.postDelayed(this, 1000)
                    }
                }
            }
        }, 1000)
    }

    private fun loadModel() {
        if (loading || engine != null) return
        loading = true
        downloadButton.isEnabled = false
        sendButton.isEnabled = false
        status.text = "Loading model on this phone… first load can take a few seconds."
        scope.launch(Dispatchers.IO) {
            try {
                if (!ModelIntegrity.matches(modelFile, MODEL_SIZE_BYTES, MODEL_SHA256)) {
                    modelFile.delete()
                    throw IllegalStateException("model_integrity_check_failed")
                }
                val newEngine = Engine(
                    EngineConfig(
                        modelPath = modelFile.absolutePath,
                        backend = Backend.CPU(),
                        cacheDir = cacheDir.absolutePath
                    )
                )
                newEngine.initialize()
                val newConversation = newEngine.createConversation(
                    ConversationConfig(
                        systemInstruction = Contents.of(
                            "You are JARVIS, a helpful personal assistant. Answer clearly and accurately. " +
                                "Use the user's language. Be honest when uncertain. You are running offline " +
                                "and cannot access live internet or current information."
                        ),
                        samplerConfig = SamplerConfig(temperature = 0.7, topK = 40, topP = 0.9)
                    )
                )
                engine = newEngine
                conversation = newConversation
                runOnUiThread {
                    loading = false
                    downloadButton.text = "Offline model ready"
                    downloadButton.isEnabled = true
                    sendButton.isEnabled = true
                    status.text = "OFFLINE AI READY • messages stay on this device"
                    addMessage("JARVIS", "Offline AI is ready. You can now chat without internet.")
                }
            } catch (e: Exception) {
                runOnUiThread {
                    loading = false
                    downloadButton.isEnabled = true
                    sendButton.isEnabled = false
                    if (e.message == "model_integrity_check_failed") {
                        downloadButton.text = "Download offline model"
                        status.text = "Model integrity check failed. The file was removed; download again."
                    } else {
                        status.text = "Model could not load: ${e.message ?: "unsupported runtime/device"}"
                    }
                }
            }
        }
    }

    private fun sendMessage() {
        val prompt = input.text.toString().trim()
        val activeConversation = conversation
        if (prompt.isEmpty()) return
        if (activeConversation == null) {
            status.text = "Download and load the offline model first."
            return
        }
        input.setText("")
        addMessage("YOU", prompt)
        sendButton.isEnabled = false
        status.text = "Thinking offline…"
        val answer = StringBuilder()
        addMessage("JARVIS", "…")
        val answerCard = messages.getChildAt(messages.childCount - 1) as LinearLayout
        val answerText = answerCard.getChildAt(1) as TextView
        scope.launch {
            try {
                activeConversation.sendMessageAsync(prompt).collect { part ->
                    answer.append(part.toString())
                    answerText.text = answer.toString()
                    (messages.parent as? ScrollView)?.fullScroll(View.FOCUS_DOWN)
                }
                status.text = "OFFLINE AI READY • no internet required"
            } catch (e: Exception) {
                answerText.text = "I couldn't complete that response: ${e.message ?: "model error"}"
                status.text = "Offline model error. You can retry."
            } finally {
                sendButton.isEnabled = true
            }
        }
    }

    override fun onDestroy() {
        handler.removeCallbacksAndMessages(null)
        scope.cancel()
        try { conversation?.close() } catch (_: Exception) {}
        try { engine?.close() } catch (_: Exception) {}
        conversation = null
        engine = null
        super.onDestroy()
    }
}
