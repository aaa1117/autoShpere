package com.autosphere.triplogger

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent

/**
 * DEBUG BUILDS ONLY. Fakes an Activity Recognition IN_VEHICLE transition so the trip pipeline
 * (foreground service, GPS recording, distance filter, grace period, summary) can be exercised
 * on an emulator, where Google's activity recognition never reports driving.
 *
 *   adb shell am broadcast -a com.autosphere.triplogger.SIM_TRANSITION \
 *       -p com.autosphere.triplogger --es transition enter --es scenario city_short
 *
 * Trips started this way have source "simulated_ar" and are excluded from real-phone analysis.
 * Limitation: Android grants foreground-service start exemptions to real activity-recognition
 * PendingIntents, not to adb broadcasts, so a "blocked" start here does not predict a real phone.
 */
class SimTransitionReceiver : BroadcastReceiver() {
  override fun onReceive(ctx: Context, intent: Intent) {
    val enter = when (intent.getStringExtra("transition")) {
      "enter" -> true
      "exit" -> false
      else -> return Store.event(ctx, "sim_transition_invalid", "transition" to intent.getStringExtra("transition"))
    }
    Store.event(
      ctx, "transition",
      "activity" to "in_vehicle", "transition" to if (enter) "enter" else "exit",
      "simulated" to true, "scenario" to intent.getStringExtra("scenario"),
    )
    val action = if (enter) TripRecorderService.ACTION_VEHICLE_ENTER else TripRecorderService.ACTION_VEHICLE_EXIT
    TripRecorderService.send(ctx, action, source = "simulated_ar")
  }
}
