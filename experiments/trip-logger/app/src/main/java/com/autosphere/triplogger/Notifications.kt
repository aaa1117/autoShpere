package com.autosphere.triplogger

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.Context
import android.content.Intent
import androidx.core.app.NotificationCompat

object Notifications {
  private const val CH_RECORDING = "recording"
  private const val CH_LABEL = "label"
  const val RECORDING_ID = 1

  /** Notification actions are limited to 3; finer labels are available in the app. */
  val QUICK_LABELS = listOf("my_car" to "My car", "passenger" to "Passenger/taxi", "not_in_vehicle" to "Not in a car")

  fun ensureChannels(ctx: Context) {
    val nm = ctx.getSystemService(NotificationManager::class.java)
    nm.createNotificationChannel(NotificationChannel(CH_RECORDING, "Trip recording", NotificationManager.IMPORTANCE_LOW))
    nm.createNotificationChannel(NotificationChannel(CH_LABEL, "Label your trip", NotificationManager.IMPORTANCE_DEFAULT))
  }

  private fun openApp(ctx: Context) = PendingIntent.getActivity(
    ctx, 0, Intent(ctx, MainActivity::class.java), PendingIntent.FLAG_IMMUTABLE,
  )

  fun recording(ctx: Context, text: String): Notification {
    ensureChannels(ctx)
    return NotificationCompat.Builder(ctx, CH_RECORDING)
      .setSmallIcon(android.R.drawable.ic_menu_mylocation)
      .setContentTitle("TEST: recording trip")
      .setContentText(text)
      .setOngoing(true)
      .setOnlyAlertOnce(true)
      .setContentIntent(openApp(ctx))
      .build()
  }

  fun update(ctx: Context, text: String) {
    ctx.getSystemService(NotificationManager::class.java).notify(RECORDING_ID, recording(ctx, text))
  }

  fun promptLabel(ctx: Context, tripId: String, summary: String) {
    ensureChannels(ctx)
    val builder = NotificationCompat.Builder(ctx, CH_LABEL)
      .setSmallIcon(android.R.drawable.ic_menu_mylocation)
      .setContentTitle("Trip finished: who was driving?")
      .setContentText(summary)
      .setContentIntent(openApp(ctx))
      .setAutoCancel(true)
    QUICK_LABELS.forEachIndexed { i, (label, title) ->
      val intent = Intent(ctx, LabelReceiver::class.java)
        .putExtra(LabelReceiver.EXTRA_TRIP, tripId)
        .putExtra(LabelReceiver.EXTRA_LABEL, label)
      val pi = PendingIntent.getBroadcast(
        ctx, tripId.hashCode() * 10 + i, intent,
        PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT,
      )
      builder.addAction(0, title, pi)
    }
    ctx.getSystemService(NotificationManager::class.java).notify(tripId.hashCode(), builder.build())
  }

  fun cancelLabelPrompt(ctx: Context, tripId: String) {
    ctx.getSystemService(NotificationManager::class.java).cancel(tripId.hashCode())
  }
}
