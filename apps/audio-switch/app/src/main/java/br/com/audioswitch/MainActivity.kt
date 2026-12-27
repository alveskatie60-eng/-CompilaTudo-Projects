package br.com.audioswitch

import android.app.Activity
import android.content.Context
import android.content.Intent
import android.media.AudioAttributes
import android.media.AudioDeviceCallback
import android.media.AudioDeviceInfo
import android.media.AudioFormat
import android.media.AudioManager
import android.media.MediaRouter2
import android.media.AudioTrack
import android.os.Build
import android.os.Bundle
import android.provider.Settings
import android.view.Gravity
import android.widget.Button
import android.widget.LinearLayout
import android.widget.TextView
import android.widget.Toast
import kotlin.math.PI
import kotlin.math.sin

class MainActivity : Activity() {
    private lateinit var audioManager: AudioManager
    private lateinit var status: TextView
    private lateinit var detail: TextView
    private lateinit var speakerButton: Button
    private lateinit var headsetButton: Button
    private var selected: AudioDeviceInfo? = null
    private var selectedLabel = "Automático"
    private var deviceCallback: AudioDeviceCallback? = null

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        audioManager = getSystemService(Context.AUDIO_SERVICE) as AudioManager
        buildScreen()
        refreshDevices()
        registerDeviceListener()
    }

    private fun buildScreen() {
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            gravity = Gravity.CENTER_HORIZONTAL
            setPadding(dp(24), dp(28), dp(24), dp(24))
            setBackgroundColor(0xFFF5F6FA.toInt())
        }
        root.addView(TextView(this).apply {
            text = "Audio Switch"
            textSize = 30f
            setTextColor(0xFF182033.toInt())
            gravity = Gravity.CENTER
            typeface = android.graphics.Typeface.DEFAULT_BOLD
        }, matchWrap())
        root.addView(TextView(this).apply {
            text = "Escolha a saída de áudio"
            textSize = 16f
            setTextColor(0xFF657087.toInt())
            gravity = Gravity.CENTER
            setPadding(0, dp(6), 0, dp(24))
        }, matchWrap())
        status = TextView(this).apply {
            textSize = 18f
            gravity = Gravity.CENTER
            setTextColor(0xFF182033.toInt())
            setPadding(dp(12), dp(18), dp(12), dp(18))
            setBackgroundColor(0xFFFFFFFF.toInt())
        }
        root.addView(status, matchWrap())
        detail = TextView(this).apply {
            textSize = 13f
            setTextColor(0xFF596579.toInt())
            gravity = Gravity.CENTER
            setPadding(dp(4), dp(12), dp(4), dp(20))
        }
        root.addView(detail, matchWrap())
        speakerButton = makeButton("Alto-falante do celular") { chooseSpeaker() }
        root.addView(speakerButton, buttonParams())
        headsetButton = makeButton("Fone com fio (P2)") { chooseHeadset() }
        root.addView(headsetButton, buttonParams())
        root.addView(makeButton("Seletor de saída do Android (todos os apps)") { openSystemOutputSwitcher() }, buttonParams())
        root.addView(makeButton("Testar saída selecionada") { playTestTone() }, buttonParams())
        root.addView(makeButton("Configurações de som do Android") {
            try { startActivity(Intent(Settings.ACTION_SOUND_SETTINGS)) }
            catch (_: Exception) { startActivity(Intent(Settings.ACTION_SETTINGS)) }
        }, buttonParams())
        root.addView(TextView(this).apply {
            text = "Use o seletor oficial de saída do Android para escolher uma rota de mídia do sistema. Os botões individuais também selecionam a rota de comunicação quando permitido e o dispositivo para o teste sonoro. O resultado do seletor pode variar conforme a versão do Android e a personalização da Motorola."
            textSize = 12f
            setTextColor(0xFF6D7482.toInt())
            setPadding(0, dp(18), 0, 0)
        }, matchWrap())
        setContentView(root)
    }

    private fun makeButton(label: String, action: () -> Unit) = Button(this).apply {
        text = label
        textSize = 15f
        isAllCaps = false
        setOnClickListener { action() }
    }
    private fun matchWrap() = LinearLayout.LayoutParams(-1, -2)
    private fun buttonParams() = LinearLayout.LayoutParams(-1, -2).apply { bottomMargin = dp(10) }
    private fun dp(value: Int) = (value * resources.displayMetrics.density).toInt()

    private fun outputDevices(): List<AudioDeviceInfo> =
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M)
            audioManager.getDevices(AudioManager.GET_DEVICES_OUTPUTS).filter { it.isSink }
        else emptyList()

    private fun wiredHeadset(): AudioDeviceInfo? = outputDevices().firstOrNull {
        it.type == AudioDeviceInfo.TYPE_WIRED_HEADPHONES ||
            it.type == AudioDeviceInfo.TYPE_WIRED_HEADSET ||
            it.type == AudioDeviceInfo.TYPE_USB_HEADSET
    }

    private fun registerDeviceListener() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M) {
            deviceCallback = object : AudioDeviceCallback() {
                override fun onAudioDevicesAdded(addedDevices: Array<out AudioDeviceInfo>) = refreshDevices()
                override fun onAudioDevicesRemoved(removedDevices: Array<out AudioDeviceInfo>) {
                    if (selected != null && outputDevices().none { it.id == selected!!.id }) {
                        selected = null
                        selectedLabel = "Automático"
                        Toast.makeText(this@MainActivity, "Fone desconectado", Toast.LENGTH_SHORT).show()
                    }
                    refreshDevices()
                }
            }
            audioManager.registerAudioDeviceCallback(deviceCallback, null)
        }
    }

    private fun refreshDevices() {
        val wired = wiredHeadset()
        status.text = if (wired != null) "Fone conectado" else "Fone não detectado"
        detail.text = if (wired != null)
            "Dispositivo: ${wired.productName}\nSeleção atual: $selectedLabel"
        else
            "Conecte um fone P2. A detecção é atualizada ao conectar ou remover.\nSeleção atual: $selectedLabel"
        headsetButton.isEnabled = wired != null
        headsetButton.alpha = if (wired != null) 1f else 0.5f
    }

    private fun openSystemOutputSwitcher() {\n        if (Build.VERSION.SDK_INT >= 34) {\n            val shown = MediaRouter2.getInstance(this).showSystemOutputSwitcher()\n            if (!shown) Toast.makeText(this, "O sistema não abriu o seletor de áudio.", Toast.LENGTH_LONG).show()\n        } else {\n            Toast.makeText(this, "O seletor integrado exige Android 14 ou superior. Abra as configurações de som.", Toast.LENGTH_LONG).show()\n            try { startActivity(Intent(Settings.ACTION_SOUND_SETTINGS)) }\n            catch (_: Exception) { startActivity(Intent(Settings.ACTION_SETTINGS)) }\n        }\n    }\n\n    private fun chooseSpeaker() {
        selected = outputDevices().firstOrNull { it.type == AudioDeviceInfo.TYPE_BUILTIN_SPEAKER }
        selectedLabel = "Alto-falante"
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
            val speaker = audioManager.availableCommunicationDevices.firstOrNull {
                it.type == AudioDeviceInfo.TYPE_BUILTIN_SPEAKER
            }
            if (speaker != null) {
                val ok = audioManager.setCommunicationDevice(speaker)
                Toast.makeText(this, if (ok) "Rota de comunicação: alto-falante" else "Android não aceitou a troca", Toast.LENGTH_SHORT).show()
            } else Toast.makeText(this, "Alto-falante disponível para o teste", Toast.LENGTH_SHORT).show()
        } else {
            @Suppress("DEPRECATION")
            run { audioManager.isSpeakerphoneOn = true }
            Toast.makeText(this, "Alto-falante selecionado para comunicação", Toast.LENGTH_SHORT).show()
        }
        refreshDevices()
    }

    private fun chooseHeadset() {
        val wired = wiredHeadset()
        if (wired == null) {
            Toast.makeText(this, "Conecte o fone com fio primeiro", Toast.LENGTH_SHORT).show()
            refreshDevices()
            return
        }
        selected = wired
        selectedLabel = "Fone com fio"
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
            val commDevice = audioManager.availableCommunicationDevices.firstOrNull { it.id == wired.id }
            if (commDevice != null) {
                val ok = audioManager.setCommunicationDevice(commDevice)
                Toast.makeText(this, if (ok) "Rota de comunicação: fone" else "Rota não aceita; teste a saída", Toast.LENGTH_SHORT).show()
            } else Toast.makeText(this, "Fone selecionado para o teste", Toast.LENGTH_SHORT).show()
        } else {
            @Suppress("DEPRECATION")
            run { audioManager.isSpeakerphoneOn = false }
            Toast.makeText(this, "Fone selecionado; rota segue o Android", Toast.LENGTH_SHORT).show()
        }
        refreshDevices()
    }

    private fun playTestTone() {
        val sampleRate = 44100
        val samples = sampleRate
        val data = ShortArray(samples) { i ->
            (sin(2.0 * PI * 660.0 * i / sampleRate) * 9000).toInt().toShort()
        }
        val format = AudioFormat.Builder().setSampleRate(sampleRate)
            .setEncoding(AudioFormat.ENCODING_PCM_16BIT)
            .setChannelMask(AudioFormat.CHANNEL_OUT_MONO).build()
        val attributes = AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_MEDIA)
            .setContentType(AudioAttributes.CONTENT_TYPE_MUSIC).build()
        val track = AudioTrack.Builder().setAudioAttributes(attributes).setAudioFormat(format)
            .setTransferMode(AudioTrack.MODE_STATIC).setBufferSizeInBytes(data.size * 2).build()
        selected?.let { device ->
            if (!track.setPreferredDevice(device))
                Toast.makeText(this, "Android recusou a rota preferida; usando rota padrão", Toast.LENGTH_LONG).show()
        }
        track.write(data, 0, data.size)
        track.setNotificationMarkerPosition(samples)
        track.setPlaybackPositionUpdateListener(object : AudioTrack.OnPlaybackPositionUpdateListener {
            override fun onMarkerReached(audioTrack: AudioTrack) { audioTrack.release() }
            override fun onPeriodicNotification(audioTrack: AudioTrack) = Unit
        })
        track.play()
    }

    override fun onDestroy() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M)
            deviceCallback?.let { audioManager.unregisterAudioDeviceCallback(it) }
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) audioManager.clearCommunicationDevice()
        super.onDestroy()
    }
}
