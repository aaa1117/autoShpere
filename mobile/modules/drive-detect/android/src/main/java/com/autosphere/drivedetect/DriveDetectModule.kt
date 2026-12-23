package com.autosphere.drivedetect

import android.os.Build
import com.google.android.gms.common.ConnectionResult
import com.google.android.gms.common.GoogleApiAvailability
import expo.modules.kotlin.exception.Exceptions
import expo.modules.kotlin.modules.Module
import expo.modules.kotlin.modules.ModuleDefinition

/**
 * AutoSphere driving detection (native Android).
 *
 * Stage 1: only reports device capabilities, so the app can decide between
 * automatic trip tracking and manual-only mode (e.g. Huawei without Google services).
 * Stage 9 adds: Activity Recognition transitions, a location foreground service,
 * and on-device pending trips. See docs/trip-detection.md.
 */
class DriveDetectModule : Module() {
  override fun definition() = ModuleDefinition {
    Name("DriveDetect")

    Function("getCapabilities") {
      val context = appContext.reactContext ?: throw Exceptions.ReactContextLost()
      val playServices = GoogleApiAvailability.getInstance()
        .isGooglePlayServicesAvailable(context) == ConnectionResult.SUCCESS
      mapOf(
        "androidSdkInt" to Build.VERSION.SDK_INT,
        "manufacturer" to Build.MANUFACTURER,
        "model" to Build.MODEL,
        "googlePlayServices" to playServices,
      )
    }
  }
}
