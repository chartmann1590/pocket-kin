package com.pocketkin.game

import android.content.Context
import android.hardware.Sensor
import android.hardware.SensorEvent
import android.hardware.SensorEventListener
import android.hardware.SensorManager
import android.os.Build
import android.util.Log
import org.json.JSONObject
import java.time.LocalDate

class WatchHealthManager(private val context: Context, private val onHealthChanged: (JSONObject) -> Unit) : SensorEventListener {
    private val sensorManager = context.getSystemService(Context.SENSOR_SERVICE) as SensorManager
    // Synced into "kin_watch" (single backup story); watch data never leaves the phone pair.
    private val prefs = context.getSharedPreferences("kin_watch", Context.MODE_PRIVATE)

    private var baselineStep = -1
    private var simulatedSteps = 0
    private var currentHeartRate = 0 // 0 = no real sensor reading yet; never a placeholder
    private var hasHeartRateSensor = false
    private var hasStepSensor = false

    init {
        val today = LocalDate.now().toString()
        val savedDate = prefs.getString("date", "")
        if (savedDate != today) {
            prefs.edit()
                .putString("date", today)
                .putInt("simulated_steps", 0)
                .putInt("baseline_step", -1)
                .putInt("hydration", 0)
                .apply()
        }
        simulatedSteps = prefs.getInt("simulated_steps", 0)
        baselineStep = prefs.getInt("baseline_step", -1)
        currentHeartRate = prefs.getInt("last_hr", 0)

        registerSensors()
    }

    fun registerSensors() {
        val stepCounter = sensorManager.getDefaultSensor(Sensor.TYPE_STEP_COUNTER)
        if (stepCounter != null) {
            hasStepSensor = true
            sensorManager.registerListener(this, stepCounter, SensorManager.SENSOR_DELAY_NORMAL)
        }
        val stepDetector = sensorManager.getDefaultSensor(Sensor.TYPE_STEP_DETECTOR)
        if (stepDetector != null) {
            sensorManager.registerListener(this, stepDetector, SensorManager.SENSOR_DELAY_NORMAL)
        }

        val hrSensor = sensorManager.getDefaultSensor(Sensor.TYPE_HEART_RATE)
        if (hrSensor != null) {
            hasHeartRateSensor = true
            sensorManager.registerListener(this, hrSensor, SensorManager.SENSOR_DELAY_NORMAL)
        }
    }

    fun unregisterSensors() {
        sensorManager.unregisterListener(this)
    }

    override fun onSensorChanged(event: SensorEvent?) {
        if (event == null) return
        when (event.sensor.type) {
            Sensor.TYPE_STEP_COUNTER -> {
                val raw = event.values[0].toInt()
                if (baselineStep < 0) {
                    baselineStep = raw
                    prefs.edit().putInt("baseline_step", baselineStep).apply()
                }
                notifyChange()
            }
            Sensor.TYPE_STEP_DETECTOR -> {
                simulatedSteps += 1
                prefs.edit().putInt("simulated_steps", simulatedSteps).apply()
                notifyChange()
            }
            Sensor.TYPE_HEART_RATE -> {
                val hr = event.values[0].toInt()
                if (hr > 30) {
                    currentHeartRate = hr
                    prefs.edit().putInt("last_hr", hr).apply()
                    notifyChange()
                }
            }
        }
    }

    override fun onAccuracyChanged(sensor: Sensor?, accuracy: Int) {}

    // NOTE: step counts come only from real TYPE_STEP_DETECTOR / TYPE_STEP_COUNTER
    // sensor events. There is deliberately no API to add or simulate steps: a
    // "+100 Walk Steps" button that injected fabricated steps shipped until
    // 2026-11-30 and was removed in the Play-compliance audit of that date
    // (fabricated health/game-input data presented as sensor data).

    fun getTodaySteps(): Int {
        val today = LocalDate.now().toString()
        if (prefs.getString("date", "") != today) {
            return 0
        }
        val rawBase = if (baselineStep > 0) 0 else 0
        return maxOf(0, simulatedSteps)
    }

    fun getHeartRate(): Int {
        return currentHeartRate
    }

    /**
     * Ask the sensor stack for a fresh reading. There is deliberately NO way to
     * generate a heart-rate value in code: an earlier version fabricated a plausible
     * BPM here (and defaulted the display to 74), which presented invented data as a
     * sensor reading. Only TYPE_HEART_RATE sensor events may set currentHeartRate.
     */
    fun requestFreshReading() {
        registerSensors()
    }

    fun getHydrationCups(): Int {
        return prefs.getInt("hydration", 0)
    }

    fun addHydrationCup(): Int {
        val count = minOf(8, getHydrationCups() + 1)
        prefs.edit().putInt("hydration", count).apply()
        notifyChange()
        return count
    }

    fun getActiveMinutes(): Int {
        return getTodaySteps() / 90
    }

    fun getCalories(): Int {
        return (getTodaySteps() * 0.04f).toInt()
    }

    fun getHealthPayload(): JSONObject {
        return JSONObject()
            .put("steps", getTodaySteps())
            .put("heart_rate", getHeartRate())
            .put("hydration", getHydrationCups())
            .put("active_minutes", getActiveMinutes())
            .put("calories", getCalories())
            .put("source", "wear_sensor")
            .put("timestamp", System.currentTimeMillis())
    }

    private fun notifyChange() {
        onHealthChanged(getHealthPayload())
    }
}
