package com.autosphere.triplogger

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class DistanceFilterTest {
  // ~0.001° latitude ≈ 111 m
  private fun fix(sec: Int, lat: Double, acc: Float = 5f) = Fix(sec * 1000L, lat, 55.27, acc, null)

  @Test fun haversineMatchesKnownDistance() {
    // Dubai Mall → Mall of the Emirates: ~12 km straight line
    val d = DistanceFilter.haversineM(25.1985, 55.2796, 25.1181, 55.2006)
    assertEquals(11_900.0, d, 500.0)
  }

  @Test fun sumsStraightDrive() {
    val f = DistanceFilter()
    for (i in 0..10) f.add(fix(i * 5, 25.0 + i * 0.001)) // 111 m every 5 s ≈ 80 km/h
    assertEquals(1_112.0, f.distanceM, 15.0)
  }

  @Test fun rejectsInaccurateFixes() {
    val f = DistanceFilter()
    f.add(fix(0, 25.0))
    f.add(fix(5, 25.01, acc = 80f)) // 1.1 km away but 80 m accuracy
    f.add(fix(10, 25.001))
    assertEquals(1, f.rejectedAccuracy)
    assertEquals(111.0, f.distanceM, 5.0)
  }

  @Test fun rejectsImpossibleJumps() {
    val f = DistanceFilter()
    f.add(fix(0, 25.0))
    f.add(fix(1, 25.01)) // 1.1 km in 1 s
    assertEquals(1, f.rejectedSpeed)
    assertEquals(0.0, f.distanceM, 0.001)
  }

  @Test fun ignoresJitterWhileParked() {
    val f = DistanceFilter()
    f.add(fix(0, 25.0))
    for (i in 1..60) f.add(fix(i * 3, 25.0 + (if (i % 2 == 0) 0.00002 else -0.00002))) // ±2 m noise
    assertEquals(0.0, f.distanceM, 0.001)
    assertTrue(f.rawDistanceM > 100) // raw sum would have counted >100 m of fake driving
  }
}
