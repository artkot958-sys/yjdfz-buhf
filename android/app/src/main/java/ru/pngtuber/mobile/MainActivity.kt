package ru.pngtuber.mobile

import android.Manifest
import android.annotation.SuppressLint
import android.app.Activity
import android.content.pm.PackageManager
import android.content.res.ColorStateList
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.graphics.Color
import android.graphics.Typeface
import android.media.AudioFormat
import android.media.AudioRecord
import android.media.MediaRecorder
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.view.Gravity
import android.view.View
import android.view.WindowManager
import android.widget.Button
import android.widget.FrameLayout
import android.widget.ImageView
import android.widget.LinearLayout
import android.widget.ProgressBar
import android.widget.SeekBar
import android.widget.TextView
import java.util.concurrent.atomic.AtomicBoolean
import kotlin.math.sqrt
import kotlin.random.Random

class MainActivity : Activity() {
    private enum class AvatarState { IDLE, TALK, BLINK }

    private val mainHandler = Handler(Looper.getMainLooper())
    private val isRecording = AtomicBoolean(false)
    private var audioRecord: AudioRecord? = null
    private var audioThread: Thread? = null
    private var avatarView: ImageView? = null
    private var microphoneStatus: TextView? = null
    private var microphoneButton: Button? = null
    private var holidayCatButton: Button? = null
    private var thresholdLabel: TextView? = null
    private var soundLevelBar: ProgressBar? = null
    private var selectedState = AvatarState.IDLE
    private var isHolidayCat = false
    private var isTalking = false
    private var manualPreviewUntil = 0L
    private var threshold = 0.025
    private var blinkTask: Runnable? = null
    private val images = mutableMapOf<AvatarState, Bitmap>()
    private val holidayImages = mutableMapOf<AvatarState, Bitmap>()

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        window.decorView.systemUiVisibility = (
            View.SYSTEM_UI_FLAG_FULLSCREEN or
                View.SYSTEM_UI_FLAG_HIDE_NAVIGATION or
                View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY or
                View.SYSTEM_UI_FLAG_LAYOUT_STABLE or
                View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION or
                View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN
            )
        val settings = getSharedPreferences("pngtuber", MODE_PRIVATE)
        threshold = settings.getInt("threshold", DEFAULT_THRESHOLD_PROGRESS) / 1000.0 + 0.01
        isHolidayCat = settings.getBoolean("holiday_cat", false)
        loadImages()
        buildScreen()
        setHolidayCat(isHolidayCat)
        scheduleBlink()
        refreshMicrophoneControls()
        if (checkSelfPermission(Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED) {
            startMicrophone()
        }
    }

    override fun onResume() {
        super.onResume()
        if (checkSelfPermission(Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED) {
            startMicrophone()
        }
    }

    override fun onPause() {
        stopMicrophone()
        super.onPause()
    }

    override fun onDestroy() {
        blinkTask?.let(mainHandler::removeCallbacks)
        stopMicrophone()
        images.values.forEach { it.recycle() }
        images.clear()
        holidayImages.values.forEach { it.recycle() }
        holidayImages.clear()
        super.onDestroy()
    }

    private fun loadImages() {
        images[AvatarState.IDLE] = decodeImage("gray_cat_idle.png")
        images[AvatarState.TALK] = decodeImage("gray_cat_talk.png")
        images[AvatarState.BLINK] = decodeImage("gray_cat_blink.png")
        holidayImages[AvatarState.IDLE] = decodeImage("santa_idle.png")
        holidayImages[AvatarState.TALK] = decodeImage("santa_talk.png")
        holidayImages[AvatarState.BLINK] = decodeImage("santa_blink.png")
    }

    private fun decodeImage(name: String): Bitmap {
        val options = BitmapFactory.Options().apply { inSampleSize = 2 }
        return assets.open(name).use { BitmapFactory.decodeStream(it, null, options)!! }
    }

    private fun buildScreen() {
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setBackgroundColor(Color.rgb(23, 27, 32))
        }
        val stage = FrameLayout(this).apply {
            setBackgroundColor(Color.GREEN)
            contentDescription = "Зелёная область хромакея"
        }
        val catImage = ImageView(this).apply {
            setImageBitmap(images[AvatarState.IDLE])
            scaleType = ImageView.ScaleType.FIT_CENTER
            contentDescription = "Кот PNGТубера"
        }
        avatarView = catImage
        stage.addView(
            catImage,
            FrameLayout.LayoutParams(FrameLayout.LayoutParams.MATCH_PARENT, FrameLayout.LayoutParams.MATCH_PARENT),
        )
        val stageLabel = label("ФОН #00FF00", 11, Color.rgb(20, 40, 20), true).apply {
            setPadding(dp(9), dp(5), dp(9), dp(5))
            setBackgroundColor(0x55FFFFFF)
        }
        stage.addView(stageLabel, FrameLayout.LayoutParams(-2, -2, Gravity.BOTTOM or Gravity.END).apply {
            setMargins(0, 0, dp(14), dp(14))
        })
        root.addView(stage, LinearLayout.LayoutParams(-1, 0, 1f))

        val controls = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(18), dp(14), dp(18), dp(16))
            setBackgroundColor(Color.rgb(23, 27, 32))
        }
        val headerRow = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
        }
        headerRow.addView(label("СТУДИЯ АВАТАРА", 17, Color.WHITE, true), LinearLayout.LayoutParams(0, -2, 1f))
        holidayCatButton = actionButton("🎄 Новогодний") {
            setHolidayCat(!isHolidayCat)
        }.apply {
            textSize = 10f
            contentDescription = "Включить или выключить новогоднего кота"
        }
        headerRow.addView(holidayCatButton, LinearLayout.LayoutParams(-2, dp(38)).apply {
            marginStart = dp(8)
        })
        controls.addView(headerRow)
        controls.addView(label("PNGТубер · режим для телефона и OBS", 12, Color.LTGRAY).apply {
            setPadding(0, dp(3), 0, dp(10))
        })

        microphoneStatus = label("Микрофон выключен", 12, Color.rgb(205, 213, 220))
        controls.addView(microphoneStatus)
        val soundMeterRow = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            setPadding(0, dp(8), 0, dp(2))
        }
        soundMeterRow.addView(label("УРОВЕНЬ", 10, Color.LTGRAY, true))
        soundLevelBar = ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal).apply {
            max = 100
            progressTintList = ColorStateList.valueOf(Color.rgb(53, 208, 111))
            progressBackgroundTintList = ColorStateList.valueOf(Color.rgb(55, 64, 74))
            contentDescription = "Текущий уровень звука с микрофона"
        }
        soundMeterRow.addView(soundLevelBar, LinearLayout.LayoutParams(0, dp(8), 1f).apply {
            marginStart = dp(10)
        })
        controls.addView(soundMeterRow)
        microphoneButton = actionButton("Включить микрофон") {
            if (checkSelfPermission(Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED) {
                if (isRecording.get()) stopMicrophone() else startMicrophone()
            } else {
                requestPermissions(arrayOf(Manifest.permission.RECORD_AUDIO), REQUEST_MICROPHONE)
            }
        }.apply { controls.addView(this, verticalMargin()) }

        controls.addView(label("Чувствительность микрофона", 12, Color.WHITE, true))
        val sensitivity = SeekBar(this).apply {
            max = 150
            progress = ((threshold - 0.01) * 1000).toInt().coerceIn(0, 150)
            setOnSeekBarChangeListener(object : SeekBar.OnSeekBarChangeListener {
                override fun onProgressChanged(seekBar: SeekBar?, progress: Int, fromUser: Boolean) {
                    threshold = 0.01 + progress / 1000.0
                    updateThresholdLabel()
                    if (fromUser) getSharedPreferences("pngtuber", MODE_PRIVATE).edit().putInt("threshold", progress).apply()
                }
                override fun onStartTrackingTouch(seekBar: SeekBar?) = Unit
                override fun onStopTrackingTouch(seekBar: SeekBar?) = Unit
            })
        }
        val sensitivityRow = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
        }
        thresholdLabel = label("", 11, Color.LTGRAY)
        sensitivityRow.addView(thresholdLabel, LinearLayout.LayoutParams(0, -2, 1f))
        sensitivityRow.addView(actionButton("Сбросить") {
            sensitivity.progress = DEFAULT_THRESHOLD_PROGRESS
            getSharedPreferences("pngtuber", MODE_PRIVATE).edit()
                .putInt("threshold", DEFAULT_THRESHOLD_PROGRESS).apply()
        }, LinearLayout.LayoutParams(-2, dp(32)))
        controls.addView(sensitivityRow)
        controls.addView(sensitivity)

        controls.addView(label("Проверка кадров", 12, Color.WHITE, true).apply {
            setPadding(0, dp(4), 0, dp(7))
        })
        val previewButtons = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL }
        listOf(
            "Спокоен" to AvatarState.IDLE,
            "Говорит" to AvatarState.TALK,
            "Моргает" to AvatarState.BLINK,
        ).forEach { (caption, state) ->
            val button = actionButton(caption) {
                manualPreviewUntil = System.currentTimeMillis() + 3500
                setAvatarState(state)
            }
            previewButtons.addView(button, LinearLayout.LayoutParams(0, dp(43), 1f).apply {
                if (caption != "Спокоен") marginStart = dp(8)
            })
        }
        controls.addView(previewButtons)
        root.addView(controls, LinearLayout.LayoutParams(-1, -2))
        setContentView(root)
        updateThresholdLabel()
    }

    private fun label(text: String, size: Int, color: Int, bold: Boolean = false) = TextView(this).apply {
        this.text = text
        textSize = size.toFloat()
        setTextColor(color)
        if (bold) setTypeface(typeface, Typeface.BOLD)
    }

    private fun actionButton(text: String, onClick: () -> Unit) = Button(this).apply {
        this.text = text
        textSize = 12f
        isAllCaps = false
        setTextColor(Color.WHITE)
        setBackgroundColor(Color.rgb(55, 64, 74))
        setOnClickListener { onClick() }
    }

    private fun verticalMargin() = LinearLayout.LayoutParams(-1, dp(46)).apply {
        topMargin = dp(8)
        bottomMargin = dp(9)
    }

    private fun updateThresholdLabel() {
        thresholdLabel?.text = "Порог: ${(threshold * 100).toInt()}%"
    }

    private fun refreshMicrophoneControls() {
        val allowed = checkSelfPermission(Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED
        microphoneButton?.text = if (isRecording.get()) "Выключить микрофон" else "Включить микрофон"
        if (!allowed) microphoneStatus?.text = "Нужно разрешить доступ к микрофону"
    }

    @SuppressLint("MissingPermission")
    private fun startMicrophone() {
        if (isRecording.get() || checkSelfPermission(Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED) {
            refreshMicrophoneControls()
            return
        }
        val sampleRate = 44100
        val minimumBytes = AudioRecord.getMinBufferSize(
            sampleRate,
            AudioFormat.CHANNEL_IN_MONO,
            AudioFormat.ENCODING_PCM_16BIT,
        )
        if (minimumBytes <= 0) {
            microphoneStatus?.text = "Не удалось запустить микрофон на этом устройстве"
            return
        }
        val bufferBytes = maxOf(minimumBytes, 4096)
        val recorder = try {
            AudioRecord(
                MediaRecorder.AudioSource.MIC,
                sampleRate,
                AudioFormat.CHANNEL_IN_MONO,
                AudioFormat.ENCODING_PCM_16BIT,
                bufferBytes,
            ).also { it.startRecording() }
        } catch (_: Exception) {
            microphoneStatus?.text = "Не удалось получить доступ к микрофону"
            refreshMicrophoneControls()
            return
        }
        if (recorder.state != AudioRecord.STATE_INITIALIZED) {
            recorder.release()
            microphoneStatus?.text = "Микрофон недоступен"
            return
        }
        audioRecord = recorder
        isRecording.set(true)
        microphoneStatus?.text = "Микрофон активен — скажи что-нибудь"
        refreshMicrophoneControls()
        audioThread = Thread({
            val samples = ShortArray(bufferBytes / 2)
            var lastTalkState: Boolean? = null
            var lastMeterUpdate = 0L
            while (isRecording.get()) {
                val count = recorder.read(samples, 0, samples.size)
                if (count <= 0) continue
                var sum = 0.0
                for (index in 0 until count) {
                    val normalized = samples[index] / 32768.0
                    sum += normalized * normalized
                }
                val rms = sqrt(sum / count)
                val now = System.currentTimeMillis()
                if (now - lastMeterUpdate >= 100) {
                    lastMeterUpdate = now
                    val meterValue = (rms * 2000).toInt().coerceIn(0, 100)
                    runOnUiThread { soundLevelBar?.progress = meterValue }
                }
                val talkingNow = rms >= threshold
                if (talkingNow != lastTalkState) {
                    lastTalkState = talkingNow
                    runOnUiThread {
                        isTalking = talkingNow
                        if (System.currentTimeMillis() >= manualPreviewUntil) {
                            setAvatarState(if (talkingNow) AvatarState.TALK else AvatarState.IDLE)
                        }
                    }
                }
            }
        }, "pngtuber-microphone").apply { isDaemon = true; start() }
    }

    private fun stopMicrophone() {
        isRecording.set(false)
        val oldRecorder = audioRecord
        audioRecord = null
        try {
            oldRecorder?.stop()
        } catch (_: IllegalStateException) {
            // Запись могла завершиться одновременно с остановкой экрана.
        }
        oldRecorder?.release()
        soundLevelBar?.progress = 0
        audioThread?.interrupt()
        audioThread = null
        if (microphoneStatus != null) {
            microphoneStatus?.text = if (checkSelfPermission(Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED) {
                "Микрофон выключен"
            } else {
                "Нужно разрешить доступ к микрофону"
            }
        }
        refreshMicrophoneControls()
    }

    private fun setHolidayCat(enabled: Boolean) {
        isHolidayCat = enabled
        getSharedPreferences("pngtuber", MODE_PRIVATE).edit().putBoolean("holiday_cat", enabled).apply()
        holidayCatButton?.text = if (enabled) "🐈 Обычный" else "🎄 Новогодний"
        holidayCatButton?.contentDescription = if (enabled) {
            "Вернуться к обычному коту"
        } else {
            "Включить новогоднего кота"
        }
        setAvatarState(selectedState)
    }

    private fun setAvatarState(state: AvatarState) {
        selectedState = state
        val frames = if (isHolidayCat) holidayImages else images
        avatarView?.setImageBitmap(frames[state])
        val catName = if (isHolidayCat) "Новогодний кот" else "Кот PNGТубера"
        avatarView?.contentDescription = when (state) {
            AvatarState.IDLE -> "$catName спокоен"
            AvatarState.TALK -> "$catName говорит"
            AvatarState.BLINK -> "$catName моргает"
        }
    }

    private fun scheduleBlink() {
        val delay = Random.nextLong(2400, 5200)
        val task = Runnable {
            if (isFinishing || isDestroyed) return@Runnable
            if (System.currentTimeMillis() >= manualPreviewUntil) {
                val returnState = if (isTalking) AvatarState.TALK else AvatarState.IDLE
                setAvatarState(AvatarState.BLINK)
                mainHandler.postDelayed({
                    if (!isFinishing && System.currentTimeMillis() >= manualPreviewUntil) setAvatarState(returnState)
                }, 180)
            }
            scheduleBlink()
        }
        blinkTask = task
        mainHandler.postDelayed(task, delay)
    }

    override fun onRequestPermissionsResult(requestCode: Int, permissions: Array<out String>, grantResults: IntArray) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults)
        if (requestCode == REQUEST_MICROPHONE) {
            if (grantResults.firstOrNull() == PackageManager.PERMISSION_GRANTED) startMicrophone()
            else microphoneStatus?.text = "Микрофон не разрешён. Его можно включить в настройках телефона."
            refreshMicrophoneControls()
        }
    }

    private fun dp(value: Int): Int = (value * resources.displayMetrics.density).toInt()

    companion object {
        private const val REQUEST_MICROPHONE = 501
        private const val DEFAULT_THRESHOLD_PROGRESS = 10
    }
}
