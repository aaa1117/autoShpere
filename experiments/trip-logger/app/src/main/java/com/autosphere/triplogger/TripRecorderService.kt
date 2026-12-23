package com.autosphere.triplogger

import android.Manifest
import android.annotation.SuppressLint
import android.app.Service
import android.bluetooth.BluetoothManager
import android.bluetooth.BluetoothProfile
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.content.pm.ServiceInfo
import android.os.BatteryManager
import android.os.Build
import android.os.Handler
import android.os.IBinder
import android.os.Looper
import androidx.core.app.ServiceCompat
import androidx.core.content.ContextCompat
import com.google.android.gms.location.LocationCallback
import com.google.android.gms.location.LocationRequest
import com.google.android.gms.location.LocationResult
import com.google.android.gms.location.LocationServices
import com.google.android.gms.location.Priority
import org.json.JSONArray
import org.json.JSONObject
import java.io.BufferedWriter
import java.io.File
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

/**
 * Foreground service that records one trip at a time.
 * Starts on IN_VEHICLE enter; ends 2 minutes after IN_VEHICLE exit (or on safety limits).
 */
class TripRecorderService : Service() {

  private val handler = Handler(Looper.getMainLooper())
  private var trip: ActiveTrip? = null
  private var a2dp: BluetoothProfile? = null

  private class ActiveTrip(
    val id: String,
    val source: String,
    val enterEventAt: Long,
    val csv: BufferedWriter,
    val batteryStart: Int,
  ) {
    val startedAt = System.currentTimeMillis()
    val filter = DistanceFilter()
    var firstFixAt: Long? = null
    var lastMovingAt = System.currentTimeMillis()
    var exitEventAt: Long? = null
    var chargingSeen = false
    val bluetoothDevices = mutableSetOf<String>()
    var startGapM: Double? = null
  }

  private val locationCallback = object : LocationCallback() {
    override fun onLocationResult(result: LocationResult) {
      val t = trip ?: return
      for (loc in result.locations) {
        val fix = Fix(loc.time, loc.latitude, loc.longitude, loc.accuracy, if (loc.hasSpeed()) loc.speed else null)
        t.csv.write("${fix.timeMs},${fix.lat},${fix.lon},${fix.accuracyM},${fix.speedMps ?: ""}\n")
        val hadFirst = t.filter.firstAccepted != null
        t.filter.add(fix)
        if (!hadFirst && t.filter.firstAccepted != null) onFirstFix(t, fix)
        if ((fix.speedMps ?: 0f) > MOVING_SPEED_MPS) t.lastMovingAt = System.currentTimeMillis()
      }
      t.csv.flush() // keep data if the OS kills us
      Notifications.update(this@TripRecorderService, "%.1f km · %d points".format(t.filter.distanceM / 1000, t.filter.accepted))
    }
  }

  private val minuteTick = object : Runnable {
    override fun run() {
      val t = trip ?: return
      if (isCharging()) t.chargingSeen = true
      sampleBluetooth(t)
      val now = System.currentTimeMillis()
      when {
        now - t.lastMovingAt > NO_MOVEMENT_TIMEOUT_MS -> endTrip("no_movement_10min")
        now - t.startedAt > MAX_TRIP_MS -> endTrip("max_duration_4h")
        else -> handler.postDelayed(this, 60_000)
      }
    }
  }

  private val graceEnd = Runnable { endTrip("vehicle_exit") }

  override fun onBind(intent: Intent?): IBinder? = null

  override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
    if (!goForeground()) {
      stopSelf()
      return START_NOT_STICKY
    }
    running = true
    when (intent?.action) {
      null -> {
        // Restarted by Android after being killed: the in-memory trip is lost (its CSV remains).
        Store.event(this, "service_restarted_by_system")
        startTrip("system_restart")
      }
      ACTION_VEHICLE_ENTER, ACTION_MANUAL_START -> {
        handler.removeCallbacks(graceEnd)
        val t = trip
        if (t == null) {
          startTrip(intent.getStringExtra(EXTRA_SOURCE) ?: "unknown")
        } else if (t.exitEventAt != null) {
          t.exitEventAt = null
          Store.event(this, "trip_resumed_within_grace", "tripId" to t.id)
        }
      }
      ACTION_VEHICLE_EXIT -> trip?.let {
        it.exitEventAt = System.currentTimeMillis()
        handler.removeCallbacks(graceEnd)
        handler.postDelayed(graceEnd, EXIT_GRACE_MS)
      }
      ACTION_MANUAL_STOP -> endTrip("manual_stop")
    }
    return START_STICKY
  }

  private fun goForeground(): Boolean = try {
    ServiceCompat.startForeground(
      this, Notifications.RECORDING_ID, Notifications.recording(this, "Starting…"),
      ServiceInfo.FOREGROUND_SERVICE_TYPE_LOCATION,
    )
    true
  } catch (e: Exception) {
    // Android 12+ background-start limits, Android 14+ missing location permission, etc.
    Store.event(this, "foreground_start_failed", "error" to e.toString())
    false
  }

  @SuppressLint("MissingPermission")
  private fun startTrip(source: String) {
    if (!Monitoring.has(this, Manifest.permission.ACCESS_FINE_LOCATION)) {
      Store.event(this, "trip_start_failed", "reason" to "no_location_permission")
      stopEverything()
      return
    }
    val id = SimpleDateFormat("yyyyMMdd-HHmmss", Locale.US).format(Date())
    val csv = File(Store.tripsDir(this), "$id.csv").bufferedWriter()
    csv.write("time_ms,lat,lon,accuracy_m,speed_mps\n")
    val t = ActiveTrip(id, source, System.currentTimeMillis(), csv, batteryPercent())
    t.chargingSeen = isCharging()
    trip = t
    Store.event(this, "trip_started", "tripId" to id, "source" to source, "battery" to t.batteryStart)

    val request = LocationRequest.Builder(Priority.PRIORITY_HIGH_ACCURACY, 3_000)
      .setMinUpdateIntervalMillis(2_000)
      .build()
    LocationServices.getFusedLocationProviderClient(this)
      .requestLocationUpdates(request, locationCallback, Looper.getMainLooper())
      .addOnFailureListener { e -> Store.event(this, "location_request_failed", "error" to e.toString()) }
    openBluetoothProxy()
    handler.postDelayed(minuteTick, 60_000)
  }

  private fun onFirstFix(t: ActiveTrip, fix: Fix) {
    t.firstFixAt = System.currentTimeMillis()
    // Distance between where the last trip ended and where this one was first seen:
    // a large value means the start of this drive (or a whole drive) was missed.
    val prefs = Store.prefs(this)
    if (prefs.contains("lastEndLat")) {
      t.startGapM = DistanceFilter.haversineM(
        prefs.getFloat("lastEndLat", 0f).toDouble(), prefs.getFloat("lastEndLon", 0f).toDouble(), fix.lat, fix.lon,
      )
    }
  }

  private fun endTrip(reason: String) {
    val t = trip ?: return stopEverything()
    trip = null
    handler.removeCallbacks(minuteTick)
    handler.removeCallbacks(graceEnd)
    LocationServices.getFusedLocationProviderClient(this).removeLocationUpdates(locationCallback)
    sampleBluetooth(t)
    t.csv.close()

    val endedAt = System.currentTimeMillis()
    val batteryEnd = batteryPercent()
    val summary = JSONObject()
      .put("id", t.id)
      .put("source", t.source)
      .put("endReason", reason)
      .put("startedAt", t.startedAt)
      .put("endedAt", endedAt)
      .put("enterEventAt", t.enterEventAt)
      .put("exitEventAt", t.exitEventAt ?: JSONObject.NULL)
      .put("firstFixAt", t.firstFixAt ?: JSONObject.NULL)
      .put("distanceM", t.filter.distanceM)
      .put("rawDistanceM", t.filter.rawDistanceM)
      .put("pointsAccepted", t.filter.accepted)
      .put("pointsRejectedAccuracy", t.filter.rejectedAccuracy)
      .put("pointsRejectedSpeed", t.filter.rejectedSpeed)
      .put("startGapM", t.startGapM ?: JSONObject.NULL)
      .put("batteryStart", t.batteryStart)
      .put("batteryEnd", batteryEnd)
      .put("chargingDuringTrip", t.chargingSeen || isCharging())
      .put("bluetoothDevices", JSONArray(t.bluetoothDevices.toList()))
      .put("device", JSONObject(Monitoring.diagnostics(this)))
    File(Store.tripsDir(this), "${t.id}.json").writeText(summary.toString(2))
    Store.event(this, "trip_ended", "tripId" to t.id, "reason" to reason, "km" to t.filter.distanceM / 1000)

    // Remember where this trip ended, for the next trip's start-gap measurement.
    lastAcceptedEnd(t)?.let { (lat, lon) ->
      Store.prefs(this).edit().putFloat("lastEndLat", lat.toFloat()).putFloat("lastEndLon", lon.toFloat()).apply()
    }
    Notifications.promptLabel(
      this, t.id,
      "%.1f km, %s".format(t.filter.distanceM / 1000, SimpleDateFormat("HH:mm", Locale.US).format(Date(t.startedAt))),
    )
    stopEverything()
  }

  private fun lastAcceptedEnd(t: ActiveTrip): Pair<Double, Double>? {
    val lines = File(Store.tripsDir(this), "${t.id}.csv").readLines().drop(1)
    val last = lines.lastOrNull { it.split(",").getOrNull(3)?.toFloatOrNull()?.let { acc -> acc <= 30f } == true }
      ?: return null
    val parts = last.split(",")
    return parts[1].toDouble() to parts[2].toDouble()
  }

  private fun stopEverything() {
    a2dp?.let { proxy ->
      getSystemService(BluetoothManager::class.java)?.adapter?.closeProfileProxy(BluetoothProfile.A2DP, proxy)
    }
    a2dp = null
    running = false
    ServiceCompat.stopForeground(this, ServiceCompat.STOP_FOREGROUND_REMOVE)
    stopSelf()
  }

  override fun onDestroy() {
    trip?.let {
      Store.event(this, "service_destroyed_during_trip", "tripId" to it.id)
      runCatching { it.csv.close() }
    }
    running = false
    super.onDestroy()
  }

  // --- Battery & Bluetooth sampling ---

  private fun batteryIntent() = registerReceiver(null, IntentFilter(Intent.ACTION_BATTERY_CHANGED))

  private fun batteryPercent(): Int {
    val i = batteryIntent() ?: return -1
    val level = i.getIntExtra(BatteryManager.EXTRA_LEVEL, -1)
    val scale = i.getIntExtra(BatteryManager.EXTRA_SCALE, 100)
    return if (level < 0) -1 else level * 100 / scale
  }

  private fun isCharging(): Boolean =
    (batteryIntent()?.getIntExtra(BatteryManager.EXTRA_PLUGGED, 0) ?: 0) != 0

  private fun bluetoothAllowed() =
    Build.VERSION.SDK_INT < 31 || Monitoring.has(this, Manifest.permission.BLUETOOTH_CONNECT)

  private fun openBluetoothProxy() {
    if (!bluetoothAllowed()) return
    val adapter = getSystemService(BluetoothManager::class.java)?.adapter ?: return
    adapter.getProfileProxy(this, object : BluetoothProfile.ServiceListener {
      override fun onServiceConnected(profile: Int, proxy: BluetoothProfile) {
        a2dp = proxy
        trip?.let { sampleBluetooth(it) }
      }
      override fun onServiceDisconnected(profile: Int) { a2dp = null }
    }, BluetoothProfile.A2DP)
  }

  @SuppressLint("MissingPermission") // bluetoothAllowed() checked
  private fun sampleBluetooth(t: ActiveTrip) {
    if (!bluetoothAllowed()) return
    a2dp?.connectedDevices?.forEach { t.bluetoothDevices.add(it.name ?: it.address) }
  }

  companion object {
    const val ACTION_VEHICLE_ENTER = "vehicle_enter"
    const val ACTION_VEHICLE_EXIT = "vehicle_exit"
    const val ACTION_MANUAL_START = "manual_start"
    const val ACTION_MANUAL_STOP = "manual_stop"
    private const val EXTRA_SOURCE = "source"

    private const val EXIT_GRACE_MS = 2 * 60_000L
    private const val NO_MOVEMENT_TIMEOUT_MS = 10 * 60_000L
    private const val MAX_TRIP_MS = 4 * 60 * 60_000L
    private const val MOVING_SPEED_MPS = 2f

    @Volatile var running = false
      private set

    fun send(ctx: Context, action: String, source: String) {
      val isStart = action == ACTION_VEHICLE_ENTER || action == ACTION_MANUAL_START
      if (!isStart && !running) {
        Store.event(ctx, "ignored_without_trip", "action" to action)
        return
      }
      val intent = Intent(ctx, TripRecorderService::class.java).setAction(action).putExtra(EXTRA_SOURCE, source)
      try {
        ContextCompat.startForegroundService(ctx, intent)
      } catch (e: Exception) {
        // e.g. ForegroundServiceStartNotAllowedException: exactly what the spike must measure.
        Store.event(ctx, "foreground_start_blocked", "action" to action, "error" to e.toString())
      }
    }
  }
}
