package com.autosphere.triplogger

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.os.SystemClock
import com.google.android.gms.location.ActivityTransition
import com.google.android.gms.location.ActivityTransitionResult
import com.google.android.gms.location.DetectedActivity

/** Receives Activity Recognition transitions and drives the trip recorder. */
class TransitionReceiver : BroadcastReceiver() {
  override fun onReceive(ctx: Context, intent: Intent) {
    val result = ActivityTransitionResult.extractResult(intent) ?: return
    for (e in result.transitionEvents) {
      val activity = activityName(e.activityType)
      val enter = e.transitionType == ActivityTransition.ACTIVITY_TRANSITION_ENTER
      // How long Android took to deliver the event after it happened.
      val deliveryDelayMs = (SystemClock.elapsedRealtimeNanos() - e.elapsedRealTimeNanos) / 1_000_000
      Store.event(
        ctx, "transition",
        "activity" to activity, "transition" to if (enter) "enter" else "exit",
        "deliveryDelayMs" to deliveryDelayMs,
      )
      if (e.activityType == DetectedActivity.IN_VEHICLE) {
        val action = if (enter) TripRecorderService.ACTION_VEHICLE_ENTER else TripRecorderService.ACTION_VEHICLE_EXIT
        TripRecorderService.send(ctx, action, source = "activity_recognition")
      }
    }
  }

  companion object {
    fun activityName(type: Int) = when (type) {
      DetectedActivity.IN_VEHICLE -> "in_vehicle"
      DetectedActivity.ON_BICYCLE -> "on_bicycle"
      DetectedActivity.ON_FOOT -> "on_foot"
      DetectedActivity.WALKING -> "walking"
      DetectedActivity.RUNNING -> "running"
      DetectedActivity.STILL -> "still"
      else -> "other_$type"
    }
  }
}

/** Re-registers detection after a reboot or app update (Android drops registrations). */
class BootReceiver : BroadcastReceiver() {
  override fun onReceive(ctx: Context, intent: Intent) {
    Store.event(ctx, "system_event", "action" to intent.action)
    if (Store.prefs(ctx).getBoolean("monitoring", false)) Monitoring.start(ctx, intent.action ?: "boot")
  }
}

/** Handles the label buttons on the "trip finished" notification. */
class LabelReceiver : BroadcastReceiver() {
  override fun onReceive(ctx: Context, intent: Intent) {
    val tripId = intent.getStringExtra(EXTRA_TRIP) ?: return
    val label = intent.getStringExtra(EXTRA_LABEL) ?: return
    Store.saveLabel(ctx, tripId, label)
    Notifications.cancelLabelPrompt(ctx, tripId)
  }

  companion object {
    const val EXTRA_TRIP = "tripId"
    const val EXTRA_LABEL = "label"
  }
}
