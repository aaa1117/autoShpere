package com.autosphere.triplogger

import kotlin.math.asin
import kotlin.math.cos
import kotlin.math.pow
import kotlin.math.sin
import kotlin.math.sqrt

/** One GPS fix. Pure data, no Android types, so the filter is unit-testable on a PC. */
data class Fix(
  val timeMs: Long,
  val lat: Double,
  val lon: Double,
  val accuracyM: Float,
  val speedMps: Float?,
)

/**
 * Accumulates trip distance from GPS fixes while rejecting noise.
 * The same rules are re-implemented in analysis/analyze.py so they can be tuned
 * offline against the raw points (which are always stored unfiltered).
 */
class DistanceFilter(
  private val maxAccuracyM: Float = 30f,
  private val maxSpeedMps: Double = 70.0, // ~250 km/h: anything faster is a GPS jump
  private val minStepM: Double = 5.0,     // ignore jitter while standing still
) {
  var distanceM = 0.0
    private set
  var rawDistanceM = 0.0
    private set
  var accepted = 0
    private set
  var rejectedAccuracy = 0
    private set
  var rejectedSpeed = 0
    private set
  var firstAccepted: Fix? = null
    private set

  private var anchor: Fix? = null
  private var previousRaw: Fix? = null

  fun add(fix: Fix) {
    previousRaw?.let { rawDistanceM += haversineM(it, fix) }
    previousRaw = fix

    if (fix.accuracyM > maxAccuracyM) {
      rejectedAccuracy++
      return
    }
    val last = anchor
    if (last == null) {
      anchor = fix
      firstAccepted = fix
      accepted++
      return
    }
    val d = haversineM(last, fix)
    val dt = (fix.timeMs - last.timeMs) / 1000.0
    if (dt <= 0 || d / dt > maxSpeedMps) {
      rejectedSpeed++
      return
    }
    if (d < minStepM) return // keep the anchor: small steps accumulate until they are real movement
    distanceM += d
    anchor = fix
    accepted++
  }

  companion object {
    private const val EARTH_RADIUS_M = 6_371_008.8

    fun haversineM(a: Fix, b: Fix): Double = haversineM(a.lat, a.lon, b.lat, b.lon)

    fun haversineM(lat1: Double, lon1: Double, lat2: Double, lon2: Double): Double {
      val p1 = Math.toRadians(lat1)
      val p2 = Math.toRadians(lat2)
      val dp = p2 - p1
      val dl = Math.toRadians(lon2 - lon1)
      val h = sin(dp / 2).pow(2) + cos(p1) * cos(p2) * sin(dl / 2).pow(2)
      return 2 * EARTH_RADIUS_M * asin(sqrt(h))
    }
  }
}
