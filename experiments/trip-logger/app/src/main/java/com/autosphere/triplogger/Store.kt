package com.autosphere.triplogger

import android.content.Context
import org.json.JSONObject
import java.io.File

/**
 * All experiment data lives in app-private storage under files/data/:
 *   events.jsonl     every detection / service / permission event (diagnostics)
 *   odometer.jsonl   readings typed by the tester (ground truth)
 *   trips/<id>.csv   raw GPS points, appended live (survives the app being killed)
 *   trips/<id>.json  trip summary, written when the trip ends
 *   labels.jsonl     tester's answer: my car / passenger / taxi / not driving
 * Nothing is uploaded. The tester exports a zip manually.
 */
object Store {
  private const val PREFS = "trip_logger"

  fun dataDir(ctx: Context): File = File(ctx.filesDir, "data").apply { mkdirs() }
  fun tripsDir(ctx: Context): File = File(dataDir(ctx), "trips").apply { mkdirs() }

  @Synchronized
  fun appendJsonLine(ctx: Context, file: String, obj: JSONObject) {
    File(dataDir(ctx), file).appendText(obj.toString() + "\n")
  }

  fun event(ctx: Context, type: String, vararg details: Pair<String, Any?>) {
    val obj = JSONObject().put("t", System.currentTimeMillis()).put("type", type)
    details.forEach { (k, v) -> obj.put(k, v ?: JSONObject.NULL) }
    appendJsonLine(ctx, "events.jsonl", obj)
  }

  fun recentEvents(ctx: Context, n: Int): List<String> {
    val f = File(dataDir(ctx), "events.jsonl")
    if (!f.exists()) return emptyList()
    return f.readLines().takeLast(n)
  }

  fun prefs(ctx: Context) = ctx.getSharedPreferences(PREFS, Context.MODE_PRIVATE)

  var Context.monitoringEnabled: Boolean
    get() = prefs(this).getBoolean("monitoring", false)
    set(v) { prefs(this).edit().putBoolean("monitoring", v).apply() }

  fun tripSummaries(ctx: Context): List<JSONObject> =
    tripsDir(ctx).listFiles { f -> f.extension == "json" }.orEmpty()
      .sortedByDescending { it.name }
      .map { JSONObject(it.readText()) }

  fun labels(ctx: Context): Map<String, String> {
    val f = File(dataDir(ctx), "labels.jsonl")
    if (!f.exists()) return emptyMap()
    return f.readLines().filter { it.isNotBlank() }.map { JSONObject(it) }
      .associate { it.getString("tripId") to it.getString("label") } // last label wins
  }

  fun saveLabel(ctx: Context, tripId: String, label: String) {
    appendJsonLine(
      ctx, "labels.jsonl",
      JSONObject().put("t", System.currentTimeMillis()).put("tripId", tripId).put("label", label),
    )
  }
}
