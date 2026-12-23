package com.autosphere.triplogger

import android.Manifest
import android.annotation.SuppressLint
import android.app.PendingIntent
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Build
import android.os.PowerManager
import androidx.core.content.ContextCompat
import com.google.android.gms.common.ConnectionResult
import com.google.android.gms.common.GoogleApiAvailability
import com.google.android.gms.location.ActivityRecognition
import com.google.android.gms.location.ActivityTransition
import com.google.android.gms.location.ActivityTransitionRequest
import com.google.android.gms.location.DetectedActivity
import com.autosphere.triplogger.Store.monitoringEnabled

/** Registers / unregisters Activity Recognition transition updates. */
object Monitoring {

  private val TRACKED = listOf(
    DetectedActivity.IN_VEHICLE,
    DetectedActivity.ON_BICYCLE,
    DetectedActivity.ON_FOOT,
    DetectedActivity.STILL,
  )

  private fun pendingIntent(ctx: Context): PendingIntent =
    PendingIntent.getBroadcast(
      ctx, 0, Intent(ctx, TransitionReceiver::class.java),
      // Must be mutable: Play Services adds the transition result as an extra.
      PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_MUTABLE,
    )

  fun has(ctx: Context, permission: String) =
    ContextCompat.checkSelfPermission(ctx, permission) == PackageManager.PERMISSION_GRANTED

  fun diagnostics(ctx: Context): Map<String, Any> {
    val pm = ctx.getSystemService(PowerManager::class.java)
    return mapOf(
      "manufacturer" to Build.MANUFACTURER,
      "model" to Build.MODEL,
      "sdkInt" to Build.VERSION.SDK_INT,
      "playServices" to (GoogleApiAvailability.getInstance()
        .isGooglePlayServicesAvailable(ctx) == ConnectionResult.SUCCESS),
      "activityRecognition" to has(ctx, Manifest.permission.ACTIVITY_RECOGNITION),
      "fineLocation" to has(ctx, Manifest.permission.ACCESS_FINE_LOCATION),
      "backgroundLocation" to has(ctx, Manifest.permission.ACCESS_BACKGROUND_LOCATION),
      "notifications" to (Build.VERSION.SDK_INT < 33 || has(ctx, Manifest.permission.POST_NOTIFICATIONS)),
      "bluetoothConnect" to (Build.VERSION.SDK_INT < 31 || has(ctx, Manifest.permission.BLUETOOTH_CONNECT)),
      "ignoringBatteryOptimizations" to pm.isIgnoringBatteryOptimizations(ctx.packageName),
    )
  }

  @SuppressLint("MissingPermission") // checked just above the call
  fun start(ctx: Context, reason: String) {
    if (!has(ctx, Manifest.permission.ACTIVITY_RECOGNITION)) {
      Store.event(ctx, "monitoring_start_failed", "reason" to "no_activity_recognition_permission")
      return
    }
    val transitions = TRACKED.flatMap { type ->
      listOf(ActivityTransition.ACTIVITY_TRANSITION_ENTER, ActivityTransition.ACTIVITY_TRANSITION_EXIT).map {
        ActivityTransition.Builder().setActivityType(type).setActivityTransition(it).build()
      }
    }
    ActivityRecognition.getClient(ctx)
      .requestActivityTransitionUpdates(ActivityTransitionRequest(transitions), pendingIntent(ctx))
      .addOnSuccessListener {
        ctx.monitoringEnabled = true
        Store.event(ctx, "monitoring_started", "reason" to reason, *diagnostics(ctx).toList().toTypedArray())
      }
      .addOnFailureListener { e ->
        Store.event(ctx, "monitoring_start_failed", "reason" to reason, "error" to e.toString())
      }
  }

  @SuppressLint("MissingPermission")
  fun stop(ctx: Context) {
    ctx.monitoringEnabled = false
    ActivityRecognition.getClient(ctx).removeActivityTransitionUpdates(pendingIntent(ctx))
    Store.event(ctx, "monitoring_stopped")
  }
}
