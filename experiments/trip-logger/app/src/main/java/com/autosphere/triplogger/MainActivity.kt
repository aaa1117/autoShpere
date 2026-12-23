package com.autosphere.triplogger

import android.Manifest
import android.annotation.SuppressLint
import android.app.Activity
import android.content.Intent
import android.graphics.Typeface
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.provider.Settings
import android.text.InputType
import android.view.View
import android.widget.Button
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import android.widget.Toast
import com.autosphere.triplogger.Store.monitoringEnabled
import org.json.JSONObject
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

/**
 * Deliberately plain UI: this is a measurement tool for testers, not product design.
 */
class MainActivity : Activity() {

  private lateinit var content: LinearLayout

  override fun onCreate(savedInstanceState: Bundle?) {
    super.onCreate(savedInstanceState)
    Notifications.ensureChannels(this)
    content = LinearLayout(this).apply {
      orientation = LinearLayout.VERTICAL
      setPadding(32, 96, 32, 64)
    }
    setContentView(ScrollView(this).apply { addView(content) })
  }

  override fun onResume() {
    super.onResume()
    render()
  }

  @Deprecated("Plain Activity API")
  override fun onRequestPermissionsResult(requestCode: Int, permissions: Array<out String>, grantResults: IntArray) {
    super.onRequestPermissionsResult(requestCode, permissions, grantResults)
    Store.event(this, "permissions_result", *permissions.zip(grantResults.map { it == 0 }.toTypedArray()).toTypedArray())
    render()
  }

  private fun render() {
    content.removeAllViews()
    val diag = Monitoring.diagnostics(this)

    title("AutoSphere Trip Logger: TEST BUILD")
    text("Measures automatic driving detection. Data stays on this phone until you export it.")

    section("1. Setup")
    text(diag.entries.joinToString("\n") { (k, v) -> "${mark(v)} $k: $v" }, mono = true)
    button("Grant permissions (location, activity, notifications, Bluetooth)") {
      val perms = mutableListOf(
        Manifest.permission.ACCESS_FINE_LOCATION,
        Manifest.permission.ACCESS_COARSE_LOCATION,
        Manifest.permission.ACTIVITY_RECOGNITION,
      )
      if (Build.VERSION.SDK_INT >= 33) perms += Manifest.permission.POST_NOTIFICATIONS
      if (Build.VERSION.SDK_INT >= 31) perms += Manifest.permission.BLUETOOTH_CONNECT
      requestPermissions(perms.toTypedArray(), 1)
    }
    button("Allow location \"all the time\"") {
      // Android 11+ sends the user to Settings for this; it must be requested separately.
      requestPermissions(arrayOf(Manifest.permission.ACCESS_BACKGROUND_LOCATION), 2)
    }
    button("Disable battery optimisation for this app") { requestIgnoreBatteryOptimisations() }

    section("2. Detection")
    val recording = TripRecorderService.running
    text("Monitoring: ${if (monitoringEnabled) "ON" else "OFF"}   ·   Recording now: ${if (recording) "YES" else "no"}")
    if (monitoringEnabled) {
      button("Stop monitoring") { Monitoring.stop(this); render() }
    } else {
      button("Start monitoring") { Monitoring.start(this, "user"); content.postDelayed({ render() }, 800) }
    }
    button(if (recording) "Manual test: STOP trip" else "Manual test: START trip (for indoor/walk testing)") {
      val action = if (recording) TripRecorderService.ACTION_MANUAL_STOP else TripRecorderService.ACTION_MANUAL_START
      TripRecorderService.send(this, action, source = "manual")
      content.postDelayed({ render() }, 800)
    }

    section("3. Odometer (ground truth)")
    text("Enter the car's odometer at the start and end of each driving day.")
    val odo = EditText(this).apply {
      hint = "Odometer km, e.g. 84213"
      inputType = InputType.TYPE_CLASS_NUMBER
    }
    content.addView(odo)
    button("Save odometer reading") {
      val km = odo.text.toString().toIntOrNull()
      if (km == null || km <= 0) {
        toast("Enter a whole number of km")
      } else {
        Store.appendJsonLine(this, "odometer.jsonl", JSONObject().put("t", System.currentTimeMillis()).put("km", km))
        toast("Saved $km km")
        odo.text.clear()
      }
    }

    section("4. Trips: please label every trip")
    val labels = Store.labels(this)
    val trips = Store.tripSummaries(this)
    if (trips.isEmpty()) text("No trips yet.")
    trips.take(30).forEach { trip -> tripRow(trip, labels[trip.getString("id")]) }

    section("5. Export")
    button("Export all data (zip)") { Exporter.share(this) }

    section("Recent events")
    text(Store.recentEvents(this, 15).reversed().joinToString("\n") { shortEvent(it) }, mono = true)
  }

  private fun tripRow(trip: JSONObject, label: String?) {
    val id = trip.getString("id")
    val start = trip.getLong("startedAt")
    val minutes = (trip.getLong("endedAt") - start) / 60_000
    text(
      "%s · %.1f km · %d min · %s\nlabel: %s".format(
        fmt(start), trip.getDouble("distanceM") / 1000, minutes, trip.getString("endReason"), label ?: "⚠ NOT LABELLED",
      ),
      mono = true,
    )
    val row = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL }
    TRIP_LABELS.forEach { (key, title) ->
      row.addView(Button(this).apply {
        text = title
        textSize = 10f
        isAllCaps = false
        setOnClickListener { Store.saveLabel(this@MainActivity, id, key); Notifications.cancelLabelPrompt(this@MainActivity, id); render() }
      }, LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f))
    }
    content.addView(row)
  }

  @SuppressLint("BatteryLife") // test build only
  private fun requestIgnoreBatteryOptimisations() {
    try {
      startActivity(Intent(Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS, Uri.parse("package:$packageName")))
    } catch (e: Exception) {
      startActivity(Intent(Settings.ACTION_IGNORE_BATTERY_OPTIMIZATION_SETTINGS))
    }
  }

  // --- tiny view helpers ---
  private fun title(s: String) = add(TextView(this).apply { text = s; textSize = 20f; setTypeface(null, Typeface.BOLD) })
  private fun section(s: String) = add(TextView(this).apply { text = s; textSize = 17f; setTypeface(null, Typeface.BOLD); setPadding(0, 40, 0, 8) })
  private fun text(s: String, mono: Boolean = false) = add(TextView(this).apply {
    text = s
    if (mono) { typeface = Typeface.MONOSPACE; textSize = 12f }
  })
  private fun button(s: String, onClick: () -> Unit) = add(Button(this).apply { text = s; isAllCaps = false; setOnClickListener { onClick() } })
  private fun add(v: View) = content.addView(v)
  private fun toast(s: String) = Toast.makeText(this, s, Toast.LENGTH_SHORT).show()
  private fun mark(v: Any) = if (v == false) "✗" else "✓"
  private fun fmt(t: Long) = SimpleDateFormat("dd MMM HH:mm", Locale.US).format(Date(t))
  private fun shortEvent(line: String) = runCatching {
    val o = JSONObject(line)
    val t = SimpleDateFormat("dd HH:mm:ss", Locale.US).format(Date(o.getLong("t")))
    o.remove("t")
    "$t ${o.remove("type")} ${o.toString().take(90)}"
  }.getOrDefault(line)

  companion object {
    val TRIP_LABELS = listOf(
      "my_car" to "My car",
      "other_car_passenger" to "Other car",
      "taxi_or_ride_hailing" to "Taxi",
      "public_transport" to "Bus/metro",
      "not_in_vehicle" to "No trip",
    )
  }
}
