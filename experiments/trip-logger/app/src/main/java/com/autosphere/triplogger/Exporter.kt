package com.autosphere.triplogger

import android.content.Context
import android.content.Intent
import android.os.Build
import androidx.core.content.FileProvider
import java.io.File
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import java.util.zip.ZipEntry
import java.util.zip.ZipOutputStream

/** Zips files/data/ and opens the Android share sheet (e-mail, Drive, WhatsApp…). */
object Exporter {
  fun share(ctx: Context) {
    val stamp = SimpleDateFormat("yyyyMMdd-HHmm", Locale.US).format(Date())
    val device = "${Build.MANUFACTURER}-${Build.MODEL}".replace(Regex("[^A-Za-z0-9-]"), "_")
    val dir = File(ctx.cacheDir, "exports").apply { mkdirs() }
    dir.listFiles()?.forEach { it.delete() } // keep only the latest export
    val zip = File(dir, "trip-logger-$device-$stamp.zip")
    val root = Store.dataDir(ctx)
    ZipOutputStream(zip.outputStream()).use { out ->
      root.walkTopDown().filter { it.isFile }.forEach { f ->
        out.putNextEntry(ZipEntry(f.relativeTo(root).path))
        f.inputStream().use { it.copyTo(out) }
        out.closeEntry()
      }
    }
    Store.event(ctx, "exported", "file" to zip.name, "bytes" to zip.length())
    val uri = FileProvider.getUriForFile(ctx, "com.autosphere.triplogger.files", zip)
    val send = Intent(Intent.ACTION_SEND)
      .setType("application/zip")
      .putExtra(Intent.EXTRA_STREAM, uri)
      .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
    ctx.startActivity(Intent.createChooser(send, "Export trip data").addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
  }
}
